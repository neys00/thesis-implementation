"""Cached stages shared by background preparation and explicitly requested renders."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import re
import xml.etree.ElementTree as ET
import cv2
import numpy as np
from PIL import Image, ImageOps
import streamlit as st
import torch

from models.model_loader import identity, infer
from models.realism import forward, revision
from pipeline import body_detection as anatomy
from pipeline.cyclegan_inference import frame, normalize, denormalize, translate
from pipeline.preprocessing import decode, body_canvas, bbox
from pipeline.settings import Adjustments, implementation_id
from pipeline.tattoo_extraction import Extraction, extract
from pipeline.tps_warping import warp, composite


@st.cache_resource(show_spinner=False)
def workers():
    torch.set_num_threads(min(4, torch.get_num_threads()))
    pool = ThreadPoolExecutor(max_workers=3, thread_name_prefix="imprint")
    pool.submit(warmup)
    return pool


def warmup():
    version = implementation_id()
    with torch.inference_mode():
        infer("unet", torch.zeros(1, 3, 512, 512), identity("unet"), version)
        if revision():
            forward(torch.zeros(1, 3, 256, 256), revision())


@st.cache_data(show_spinner=False, max_entries=16)
def prepare(key, svg, _data):
    if svg:
        import resvg_py

        if len(_data) > 2_000_000:
            raise ValueError("SVG designs must be under 2 MB.")
        source = _data.decode("utf-8-sig")
        if re.search(
            r"<!DOCTYPE|<!ENTITY|@import|url\(\s*[^#]|<\s*(?:image|script|foreignObject)\b",
            source,
            re.I,
        ):
            raise ValueError(
                "Export the SVG as standalone vector paths or upload a PNG."
            )
        root = ET.fromstring(source)
        if any(
            k.endswith("href") and not v.startswith("#")
            for e in root.iter()
            for k, v in e.attrib.items()
        ):
            raise ValueError("Linked files are unsupported. Upload standalone artwork.")
        box = root.get("viewBox", "").replace(",", " ").split()
        if len(box) == 4:
            w, h = map(float, box[2:])
        else:
            w, h = [
                float(root.get(k, "0").removesuffix("px")) for k in ("width", "height")
            ]
        if not (0 < w <= 1e6 and 0 < h <= 1e6):
            raise ValueError("The SVG needs a valid viewBox.")
        _data = resvg_py.svg_to_bytes(
            svg_string=source,
            width=max(1, round(1024 * w / max(w, h))),
            height=max(1, round(1024 * h / max(w, h))),
        )
    return decode(_data)


def artwork(key, _photo):
    return Extraction(**_artwork_data(key, _photo))


@st.cache_data(show_spinner=False, max_entries=16)
def _artwork_data(key, _photo):
    rgb = _photo.rgb
    edges = np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]))
    if (
        _photo.alpha is None
        and np.quantile(edges.min(axis=1), 0.05) > 235
        and (rgb.min(axis=2) > 230).mean() > 0.75
        and np.quantile(np.ptp(rgb, axis=2), 0.99) < 12
    ):
        # Fine graphite lines can disappear in a learned foreground silhouette.
        mask = (cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) < 236).astype(np.uint8) * 255
        route = ("Plain background", mask)
    else:
        route = None
    ink = extract(_photo, "Automatic", 0.5, identity("unet"), implementation_id(), route=route)
    # Keep application class identities out of the pickle cache across Studio reloads.
    return dict(artwork=ink.artwork, mask=ink.mask, method=ink.method,
                device=ink.device, warning=ink.warning)


@st.cache_data(show_spinner=False, max_entries=16)
def suggestion(key, _photo):
    body, valid = body_canvas(_photo)
    detected = anatomy.detect(body, valid, identity("pose"), implementation_id())
    for r in sorted(detected.regions, key=lambda r: r.confidence or 0, reverse=True):
        if r.label in ("Forearm", "Upper arm"):
            return "Arm"
        if r.label in ("Thigh", "Lower leg"):
            return "Leg"
        if r.label == "Back":
            return "Back"
    return None


def cropped_art(ink):
    x, y, r, b = bbox(ink.mask)
    pad = max(3, round(0.04 * max(r - x, b - y)))
    ys = slice(max(0, y - pad), min(ink.mask.shape[0], b + pad))
    xs = slice(max(0, x - pad), min(ink.mask.shape[1], r + pad))
    return np.dstack((ink.artwork[ys, xs], ink.mask[ys, xs]))


@st.cache_data(show_spinner=False, max_entries=12)
def geometry(body_hash, design_hash, part, x, y, size, angle, _body, _ink):
    base, valid = body_canvas(_body)
    left, t, r, b = bbox(valid)
    polygon = np.float32([[left, t], [r - 1, t], [r - 1, b - 1], [left, b - 1]])
    region = anatomy.Region(part, polygon, valid, 0, "Confirmed placement", None, False)
    settings = Adjustments(size=size, rotation=angle)
    warped = warp(
        _ink,
        region,
        settings,
        (left + x * (r - left), t + y * (b - t), r - left, b - t),
    )
    return base, warped, (left, t, r, b)


def integrate(base, full, mask, translated, translated_skin, crop_bounds, opacity):
    """Transfer the generator's ink response onto the original photograph."""
    if opacity <= 0:
        return base.copy()
    x, y, r, b = crop_bounds
    left, top = max(x, 0), max(y, 0)
    right, bottom = min(r, full.shape[1]), min(b, full.shape[0])
    area = np.s_[top:bottom, left:right]

    def project(image):
        mapped = cv2.resize(image.astype(np.float32), (r - x, b - y), interpolation=cv2.INTER_CUBIC)
        return mapped[top-y:bottom-y, left-x:right-x].clip(0, 255)

    skin = base[area].astype(np.float32)
    composite_rgb = full[area].astype(np.float32)
    skin_light = cv2.cvtColor(skin, cv2.COLOR_RGB2GRAY)
    ink_depth = np.maximum(skin_light - cv2.cvtColor(composite_rgb, cv2.COLOR_RGB2GRAY), 0)
    density = (ink_depth / np.maximum(skin_light, 1)).clip(0, 1)[:, :, None]

    # Both passes see the same shadow and texture. Their channel ratios isolate
    # the change caused by ink. The offset stabilizes ratios in deep shadows.
    transmission = (project(translated) + 16) / (project(translated_skin) + 16)
    correction = skin * transmission.clip(0.05, 1.25) - composite_rgb
    correction = cv2.GaussianBlur(correction, (0, 0), 0.9)
    limit = np.minimum(48, ink_depth)[:, :, None]
    coverage = mask[area].astype(np.float32)[:, :, None] / 255
    ink_rgb = composite_rgb + 0.5 * opacity * coverage * np.clip(correction, -limit, limit)

    # Dark ink takes on less of the skin's colour. Keep the high-resolution
    # stroke luminance and let a small amount of reflected light reach dense ink.
    luminance = cv2.cvtColor(ink_rgb, cv2.COLOR_RGB2GRAY)[:, :, None]
    ink_rgb += np.sqrt(density) * (luminance - ink_rgb)
    ink_rgb += np.minimum(18, 0.08 * skin_light)[:, :, None] * density**2
    out = full.copy()
    out[area] = np.rint(ink_rgb.clip(0, 255)).astype(np.uint8)
    return out


def translate_photo(image, mask, bounds, version):
    if isinstance(version, tuple):
        crop, _, info = frame(image, mask, bounds)
        raw, _, _ = translate(crop, version[0], version[1])
        return raw, info["crop_xyxy"]
    left, top, right, bottom = bounds
    photo = Image.fromarray(image[top:bottom, left:right])
    scale = 256 / max(photo.size)
    width, height = (max(1, round(n * scale)) for n in photo.size)
    lanczos = Image.Resampling.LANCZOS
    resized = np.asarray(photo.resize((width, height), lanczos))
    x, y = (256 - width) // 2, (256 - height) // 2
    crop = np.pad(resized, ((y, 256-height-y), (x, 256-width-x), (0, 0)), mode="reflect")
    raw = denormalize(forward(normalize(crop), version))
    return raw[y:y+height, x:x+width], bounds


@st.cache_data(show_spinner=False, max_entries=8)
def refined(key, version, _base, _full, _mask, _bounds, opacity):
    if opacity <= 0:
        return _base.copy()
    translated, crop_bounds = translate_photo(_full, _mask, _bounds, version)
    translated_skin, _ = translate_photo(_base, _mask, _bounds, version)
    return integrate(_base, _full, _mask, translated, translated_skin, crop_bounds, opacity)


def placed_composite(body_hash, design_hash, part, placement, body, ink):
    base, warped, bounds = geometry(
        body_hash, design_hash, part, *placement[:4], body, ink
    )
    opacity = placement[4]
    full = composite(base, warped, opacity)
    return base, warped, bounds, full


def generate(body_hash, design_hash, part, placement, body, ink_future, progress, prepared=None):
    base, warped, bounds, full = prepared if prepared is not None else placed_composite(
        body_hash, design_hash, part, placement, body, ink_future.result())
    opacity = placement[4]
    result = {"Original": base, "TPS": full}
    warning = None
    progress("Refining the tattoo")
    try:
        version = revision() or (identity("cyclegan"), implementation_id())
        result["Refined"] = refined(
            (body_hash, design_hash, part, placement),
            version,
            base,
            full,
            warped.mask,
            bounds,
            opacity,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        warning = str(exc)
    left, t, r, b = bounds
    return (
        {k: v[t:b, left:r] for k, v in result.items()},
        warped.mask[t:b, left:r],
        warning,
        (warped, bounds, opacity),
    )


def full_export(data, design, images, mask, choice, geometry):
    """Sample the original design at destination pixel centers in strips on download."""
    warped, bounds, opacity = geometry
    with Image.open(BytesIO(data)) as im:
        original = np.asarray(ImageOps.exif_transpose(im).convert("RGB"))
    h, w = original.shape[:2]
    if np.array_equal(original, images["Original"]):
        buf = BytesIO()
        Image.fromarray(images[choice]).save(buf, format="PNG")
        return buf.getvalue()
    if design["name"].lower().endswith(".svg"):
        raw = design["photo"].rgb
    else:
        with Image.open(BytesIO(design["data"])) as im:
            rgba = ImageOps.exif_transpose(im).convert("RGBA")
            white = Image.new("RGB", rgba.size, "white")
            white.paste(rgba, mask=rgba.getchannel("A"))
            raw = np.asarray(white)
    gray = cv2.cvtColor(raw, cv2.COLOR_RGB2GRAY)
    ox, oy, _, _ = warped.info["source_crop_xyxy"]
    sy, sx = design["photo"].rgb.shape[:2]
    left, t, r, b = bounds
    transform = cv2.createThinPlateSplineShapeTransformer()
    transform.estimateTransformation(
        warped.target[None],
        warped.source[None],
        [cv2.DMatch(i, i, 0.0) for i in range(49)],
    )
    coverage = cv2.resize(mask, (w, h), interpolation=cv2.INTER_LINEAR)
    coverage[cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST) == 0] = 0
    out = original.copy()
    residual = None
    if choice == "Refined":
        residual = cv2.resize(
            images[choice].astype(np.int16) - images["TPS"].astype(np.int16), (w, h)
        )
    for start in range(0, h, 128):
        rows, cols = np.nonzero(coverage[start : start + 128])
        rows += start
        if not len(rows):
            continue
        pos = np.column_stack(
            (
                left + (cols + 0.5) * (r - left) / w - 0.5,
                t + (rows + 0.5) * (b - t) / h - 0.5,
            )
        ).astype(np.float32)
        uv = transform.applyTransformation(pos[None])[1][0]
        # Sample between source pixels so angled strokes also have smooth edges in the PNG.
        x = np.clip((uv[:, 0] + ox + 0.5) * gray.shape[1] / sx - 0.5, 0, gray.shape[1] - 1)
        y = np.clip((uv[:, 1] + oy + 0.5) * gray.shape[0] / sy - 0.5, 0, gray.shape[0] - 1)
        x0, y0 = x.astype(int), y.astype(int)
        x1, y1 = np.minimum(x0 + 1, gray.shape[1] - 1), np.minimum(y0 + 1, gray.shape[0] - 1)
        dx, dy = x - x0, y - y0
        upper = (1 - dx) * gray[y0, x0] + dx * gray[y0, x1]
        lower = (1 - dx) * gray[y1, x0] + dx * gray[y1, x1]
        darkness = 1 - ((1 - dy) * upper + dy * lower) / 255
        strength = darkness * coverage[rows, cols] / 255 * opacity
        painted = original[rows, cols] * (1 - strength[:, None])
        if residual is not None:
            painted += residual[rows, cols]
        out[rows, cols] = np.clip(painted, 0, 255).round().astype(np.uint8)
    buf = BytesIO()
    Image.fromarray(out).save(buf, format="PNG")
    return buf.getvalue()
