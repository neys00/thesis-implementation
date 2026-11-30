import io
import warnings
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from pipeline.settings import CONFIG

RESIZE = Image.Resampling


@dataclass
class InputImage:
    rgb: np.ndarray  # Aspect-preserving working image, without padding
    alpha: np.ndarray | None
    original_size: tuple
    oriented_size: tuple
    format: str
    network_rgb: np.ndarray  # Direct RGB bilinear resize for the native U-Net


def decode(data):
    if not data or len(data) > CONFIG["max_file_bytes"]:
        raise ValueError("Choose a nonempty image of at most 16 MiB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as im:
                fmt, original = im.format, im.size
                if fmt not in ("JPEG", "PNG", "WEBP"):
                    raise ValueError("Choose a PNG, JPEG or WebP image.")
                if (
                    min(original) < 2
                    or max(original) > 16384
                    or im.width * im.height > CONFIG["max_pixels"]
                ):
                    raise ValueError(
                        "Invalid dimensions. Use at most 16 megapixels and 16,384 pixels per side."
                    )
                if getattr(im, "n_frames", 1) != 1:
                    raise ValueError("Export a single still image before uploading.")
                im.verify()
            with Image.open(io.BytesIO(data)) as im:
                im = ImageOps.exif_transpose(im)
                oriented = im.size
                size = CONFIG["working_size"]
                dims = tuple(max(1, round(n * size / max(oriented))) for n in oriented)
                if min(dims) < 8:
                    raise ValueError("The image is too narrow on the working canvas. Crop and retry.")
                rgba = im.convert("RGBA")
                alpha = rgba.getchannel("A")
                has_alpha = alpha.getextrema()[0] < 255
                white = Image.new("RGB", oriented, "white")
                white.paste(rgba, mask=alpha)
                rgb = np.asarray(white.resize(dims, RESIZE.BILINEAR))
                native = np.asarray(white.resize((512, 512), RESIZE.BILINEAR))
                alpha = np.asarray(alpha.resize(dims, RESIZE.NEAREST)) if has_alpha else None
                return InputImage(rgb, alpha, original, oriented, fmt, native)
    except (
        OSError,
        SyntaxError,
        UnidentifiedImageError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise ValueError(
            "Cannot safely decode this image. Re-export a still PNG, JPEG or WebP."
        ) from exc


def body_canvas(photo):
    size = CONFIG["working_size"]
    h, w = photo.rgb.shape[:2]
    x, y = (size - w) // 2, (size - h) // 2
    canvas = np.full((size, size, 3), 24, np.uint8)
    canvas[y : y + h, x : x + w] = photo.rgb
    valid = np.zeros((size, size), np.uint8)
    valid[y : y + h, x : x + w] = (
        255 if photo.alpha is None else (photo.alpha >= 240).astype("uint8") * 255
    )
    return canvas, valid


def bbox(mask):
    y, x = np.nonzero(mask)
    if not len(x):
        raise ValueError("The foreground mask is empty. Check extraction or choose a clearer design.")
    return int(x.min()), int(y.min()), int(x.max() + 1), int(y.max() + 1)
