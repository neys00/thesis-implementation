"""Research/diagnostic pipeline; the Streamlit Studio uses studio_render.py."""

import hashlib
from dataclasses import asdict, dataclass, field
from time import perf_counter

import cv2
import numpy as np

from models.model_loader import device, identity
from pipeline.body_detection import detect, select
from pipeline.cyclegan_inference import frame, translate
from pipeline.preprocessing import bbox, body_canvas, decode
from pipeline.settings import CONFIG, implementation_id
from pipeline.tattoo_extraction import classify, extract, segment
from pipeline.tps_warping import composite, warp


@dataclass
class Stage:
    key: tuple
    value: object
    seconds: float
    error: str | None


class SessionCache:
    """One entry per stage. The owner is a single Streamlit session."""

    def __init__(self):
        self.entries = {}

    def run(self, name, key, fn, progress, timings):
        entry = self.entries.get(name)
        reused = entry is not None and entry.key == key
        if not reused:
            progress(name)
            start = perf_counter()
            try:
                value, error = fn(), None
            except Exception as exc:
                value, error = None, str(exc) or type(exc).__name__
            entry = Stage(key, value, perf_counter() - start, error)
            self.entries[name] = entry
        timings[name] = dict(seconds=entry.seconds, reused=reused)
        if entry.error:
            raise ValueError(entry.error)
        return entry.value

    def regenerate(self):
        for k, v in list(self.entries.items()):
            if v.error or k in ("Warp tattoo", "Composite ink", "Frame tattoo", "Translate appearance"):
                del self.entries[k]


@dataclass
class Result:
    images: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)


def overlay(rgb, polygon=None, points=None):
    out = np.ascontiguousarray(rgb.copy())
    if polygon is not None:
        cv2.polylines(out, [np.rint(polygon).astype(np.int32)], True, (183, 222, 179), 2, cv2.LINE_AA)
    if points is not None:
        for x, y in points:
            cv2.circle(out, (round(float(x)), round(float(y))), 2, (254, 178, 95), -1, cv2.LINE_AA)
    return out


def process(body_bytes, tattoo_bytes, settings, cache, progress=lambda name: None, on_composite=None):
    start = perf_counter()
    version = implementation_id()
    hashes = {k: identity(k) for k in CONFIG["models"]}
    target = device()
    result = Result()
    meta, images = result.meta, result.images
    bh, th = [hashlib.sha256(v).hexdigest() if v is not None else None for v in (body_bytes, tattoo_bytes)]
    meta.update(
        implementation_sha256=version,
        input_sha256=dict(body=bh, tattoo=th),
        working_resolution=[512, 512],
        models={
            k: dict(
                file=v["file"],
                sha256=hashes[k],
                expected_sha256=v["sha256"],
                status="Idle",
                **({"native_size": v["size"]} if "size" in v else {}),
            )
            for k, v in CONFIG["models"].items()
        },
        experiment=CONFIG["experiment"],
        preprocess_id=CONFIG["preprocess_id"],
        settings=asdict(settings),
        timings={},
        warnings=[],
        errors=[],
        inputs={},
        devices={},
        assisted=False,
    )

    def run(name, keys, fn):
        return cache.run(name, (version, *keys), fn, progress, meta["timings"])

    def error(stage, exc):
        meta["errors"].append(dict(stage=stage, message=str(exc)))

    def finish():
        meta["elapsed_this_run_s"] = perf_counter() - start
        meta["stage_processing_s"] = sum(t["seconds"] for t in meta["timings"].values())
        return result

    body = valid = detection = ink = None
    if body_bytes is not None:
        try:
            photo = run("Decode body", [bh], lambda: decode(body_bytes))
            body, valid = run("Prepare canvas", [bh], lambda: body_canvas(photo))
            images["Body canvas"] = body
            images["Original body"] = photo.rgb
            meta["inputs"]["body"] = dict(
                encoded_size=photo.original_size,
                oriented_size=photo.oriented_size,
                format=photo.format,
                content_xyxy=bbox(valid),
            )
            detection = run(
                "Detect placement",
                [bh, hashes["pose"]],
                lambda: detect(body, valid, hashes["pose"], version),
            )
            meta["warnings"].extend(detection.warnings)
            meta["models"]["pose"]["status"] = (
                "Inference completed" if detection.pose_ran else "Unavailable"
            )
            if detection.pose_ran:
                meta["devices"]["pose"] = "CPU"
            meta["landmarks"] = detection.landmarks
            if detection.person is not None:
                images["Person segmentation"] = detection.person
            if detection.landmarks:
                images["Pose landmarks"] = overlay(
                    body,
                    points=[(p["x"], p["y"]) for p in detection.landmarks if p["visibility"] > 0.5],
                )
            if detection.regions:
                meta["proposals"] = [
                    dict(
                        label=r.label,
                        side=r.side,
                        method=r.method,
                        landmark_visibility_presence_min=r.confidence,
                        automatic=r.automatic,
                        polygon=r.polygon.tolist(),
                    )
                    for r in detection.regions
                ]
                proposed = body.copy()
                for r in detection.regions:
                    proposed = overlay(proposed, r.polygon)
                images["Placement proposals"] = proposed
        except Exception as exc:
            error("Body photograph", exc)
    if tattoo_bytes is not None:
        try:
            photo = run("Decode design", [th], lambda: decode(tattoo_bytes))
            images["Original design"] = photo.rgb
            meta["inputs"]["tattoo"] = dict(
                encoded_size=photo.original_size, oriented_size=photo.oriented_size, format=photo.format
            )
            route = run(
                "Identify design type", (th, settings.method), lambda: classify(photo, settings.method)
            )
            effective = route[0]
            prediction = None
            ek = (th, effective)
            if effective == "U-Net":
                meta["models"]["unet"]["status"] = "Unavailable"
                network_key = (th, hashes["unet"], target)
                prediction = run(
                    "Segment tattoo", network_key, lambda: segment(photo, hashes["unet"], version)
                )
                meta["models"]["unet"]["status"] = "Inference completed · epoch 18"
                meta["devices"]["extraction"] = prediction[1]
                ek = (network_key, effective, settings.threshold)
            meta["extraction"] = effective
            ink = run(
                "Extract foreground",
                ek,
                lambda: extract(
                    photo, effective, settings.threshold, hashes["unet"], version, route, prediction
                ),
            )
            meta["extraction"] = ink.method
            meta["devices"]["extraction"] = ink.device
            if ink.warning:
                meta["warnings"].append(ink.warning)
            images["Extracted artwork"] = np.dstack((ink.artwork, ink.mask))
            images["Foreground mask"] = ink.mask
        except Exception as exc:
            error("Tattoo extraction", exc)
    if detection is None or ink is None:
        return finish()
    sk = (
        bh,
        hashes["pose"],
        ek,
        settings.assisted,
        settings.bounds,
        settings.region,
        settings.proposal_index,
    )
    try:
        x0, y0, x1, y1 = bbox(ink.mask)
        region = run(
            "Choose region", sk, lambda: select(detection, valid, settings, (x1 - x0) / (y1 - y0))
        )
        meta.update(
            region=region.label,
            side=region.side,
            placement=region.method,
            landmark_visibility_presence_min=region.confidence,
            assisted=settings.assisted or settings.region != "Automatic",
            placement_polygon=region.polygon.tolist(),
            region_axis_degrees=region.angle,
        )
        images["Placement region mask"] = region.mask
        images["Placement polygon"] = overlay(body, region.polygon)
        wk = (sk, settings.size, settings.rotation, settings.x, settings.y, settings.mirrored)
        warped = run("Warp tattoo", wk, lambda: warp(ink, region, settings))
        images.update(
            {
                "Source grid": overlay(warped.source_crop, points=warped.source),
                "Destination grid": overlay(body, region.polygon, warped.target),
                "Warped tattoo": warped.artwork,
                "Warped mask": warped.mask,
            }
        )
        meta["tps"] = dict(
            **warped.info,
            source_points=warped.source.tolist(),
            destination_points=warped.target.tolist(),
            grid=[CONFIG["grid_size"], CONFIG["grid_size"]],
            direction="destination to source",
            feather_kernel=[5, 5],
        )
        ck = (wk, settings.ink)
        full = run("Composite ink", ck, lambda: composite(body, warped, settings.ink))
        images["TPS preview"] = full
        change = (body.astype(np.int16) - full).max(axis=2)
        visible = change > 0
        meta["ink_on_body"] = {
            "changed_pixels": int(visible.sum()),
            "max_channel_change": int(change.max()),
            "bounds_xyxy": bbox(visible) if visible.any() else None,
        }
    except Exception as exc:
        error("Placement / TPS", exc)
        return finish()
    if on_composite and not meta["timings"]["Composite ink"]["reused"]:
        on_composite(full)
    try:
        crop, crop_mask, info = run(
            "Frame tattoo", ck, lambda: frame(full, warped.mask, meta["inputs"]["body"]["content_xyxy"])
        )
        images["CycleGAN input"], images["CycleGAN crop mask"] = crop, crop_mask
        meta["framing"] = info
        raw, used, warning = run(
            "Translate appearance",
            (ck, hashes["cyclegan"], target),
            lambda: translate(crop, hashes["cyclegan"], version),
        )
        meta["devices"]["cyclegan"] = used
        meta["models"]["cyclegan"]["status"] = "Inference completed · step 7,000"
        if warning:
            meta["warnings"].append(warning)
        images["CycleGAN native"] = raw
        from PIL import Image

        images["CycleGAN display"] = np.asarray(
            Image.fromarray(raw).resize((512, 512), Image.Resampling.LANCZOS)
        )
    except Exception as exc:
        meta["models"]["cyclegan"]["status"] = "Unavailable"
        error("CycleGAN", exc)
    return finish()
