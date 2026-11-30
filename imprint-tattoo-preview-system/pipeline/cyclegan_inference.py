import math

import numpy as np
import torch
from PIL import Image

from models.model_loader import infer
from pipeline.preprocessing import RESIZE, bbox
from pipeline.settings import CONFIG


def frame(composite, mask, photo_bounds=None):
    if composite.shape[:2] != mask.shape:
        raise ValueError("CycleGAN framing requires aligned TPS pixels and mask.")
    ox = oy = 0
    if photo_bounds is not None:
        ox, oy, right, bottom = photo_bounds
        composite, mask = composite[oy:bottom, ox:right], mask[oy:bottom, ox:right]
    mask = (mask >= 128).astype(np.uint8) * 255
    if np.count_nonzero(mask) < max(10, mask.size * 0.00001) or np.all(mask):
        raise ValueError(
            "Too little usable foreground or context for the training-domain crop. Enlarge the tattoo."
        )
    x0, y0, x1, y1 = bbox(mask)
    side = math.ceil(max(x1 - x0, y1 - y0) / CONFIG["target_occupancy"])
    left, top = (x0 + x1 - side) // 2, (y0 + y1 - side) // 2
    h, w = mask.shape
    pads = ((max(0, -top), max(0, top + side - h)), (max(0, -left), max(0, left + side - w)))
    y, x = top + pads[0][0], left + pads[1][0]

    def crop(array, method):
        padding = pads + (((0, 0),) if array.ndim == 3 else ())
        padded = np.pad(array, padding, mode="reflect" if array.ndim == 3 else "constant")
        return np.array(Image.fromarray(padded[y : y + side, x : x + side]).resize((256, 256), method))

    native_mask = crop(mask, RESIZE.NEAREST)
    if np.count_nonzero(native_mask) < 10:
        raise ValueError("Tattoo foreground disappeared in the native crop. Increase tattoo size.")
    return (
        crop(composite, RESIZE.LANCZOS),
        native_mask,
        dict(
            mask_bbox=[ox + x0, oy + y0, ox + x1, oy + y1],
            crop_xyxy=[ox + left, oy + top, ox + left + side, oy + top + side],
            padding_yx=pads,
            target_occupancy=CONFIG["target_occupancy"],
            context_scale=CONFIG["context_scale"],
        ),
    )


def normalize(rgb):
    return torch.from_numpy(rgb.astype(np.float32)).permute(2, 0, 1)[None] / 127.5 - 1


def denormalize(output):
    if tuple(output.shape) != (1, 3, 256, 256) or not torch.isfinite(output).all():
        raise ValueError("CycleGAN returned invalid output values or dimensions.")
    return ((output[0].permute(1, 2, 0).clamp(-1, 1) + 1) * 127.5).round().byte().numpy()


def translate(rgb, actual, version):
    out, device, warning = infer("cyclegan", normalize(rgb), actual, version)
    return denormalize(out), device, warning
