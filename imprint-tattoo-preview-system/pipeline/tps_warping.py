from dataclasses import dataclass
from xml.etree import ElementTree as ET

import cv2
import numpy as np

from models.phase2_tps import (
    generate_back_guided_control_points,
    generate_region_control_points,
    generate_tattoo_control_points,
)
from pipeline.preprocessing import bbox
from pipeline.settings import CONFIG


def rotation(angle):
    theta = np.deg2rad(angle)
    return np.array(
        [[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]], np.float32
    )


def back_guides(polygon):
    # A row-wise silhouette midline is a geometric proxy. The original helper
    # consumes CVAT guide labels, so serialize the observed proxy in that schema.
    y0, y1 = polygon[:, 1].min(), polygon[:, 1].max()
    ys = np.linspace(y0 + 1, y1 - 1, 23)
    curves = [[], [], []]
    for y in ys:
        hits = []
        for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
            if min(a[1], b[1]) <= y < max(a[1], b[1]):
                hits.append(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
        if len(hits) >= 2:
            left, right = min(hits), max(hits)
            for curve, x in zip(curves, (left, (left + right) / 2, right)):
                curve.append((x, y))
    item = ET.Element("image", width="512", height="512")
    for label, curve in zip(("left outer", "spine_center", "right outer"), curves):
        if len(curve) >= 2:
            ET.SubElement(
                item,
                "points",
                label=label,
                points=";".join(f"{x:.4f},{y:.4f}" for x, y in curve),
            )
    return [item]


def make_grid(source, region, settings, grid_size=None):
    grid_size = int(CONFIG["grid_size"]) if grid_size is None else grid_size
    center = region.polygon.mean(0)
    rot = rotation(region.angle)
    # Fit in the local longitudinal frame. Map back to canvas before clipping.
    local = (region.polygon - center) @ rot + 256.0
    target = generate_region_control_points(
        local, source, grid_size=grid_size, fit_scale=settings.size
    )
    if region.label == "Back":
        target = generate_back_guided_control_points(
            target, back_guides(local), local, 512, 512
        )
    target = (target - 256.0) @ rot.T + center
    pivot = target.mean(0)
    return (
        (target - pivot) @ rotation(settings.rotation).T
        + pivot
        + [settings.x, settings.y]
    ).astype(np.float32)


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def validate_grids(src, dst, grid_size=None):
    if grid_size is None:
        grid_size = int(round(np.sqrt(len(src))))
    if grid_size < 3:
        raise ValueError("TPS needs a control grid with at least 3 points per side.")
    for pts in (src, dst):
        if pts.shape != (grid_size * grid_size, 2) or not np.isfinite(pts).all():
            raise ValueError(
                f"TPS needs {grid_size * grid_size} finite paired coordinates."
            )
        grid = pts.reshape(grid_size, grid_size, 2)
        right = np.diff(grid, axis=1)
        down = np.diff(grid, axis=0)
        areas = np.stack(
            [cross(right[:-1], down[:, :-1]), cross(right[1:], down[:, 1:])]
        )
        if areas.min() <= 0.025 or areas.max() / areas.min() > 25:
            raise ValueError(
                "TPS grid is collapsed, folded or excessively distorted. Increase tattoo size or change bounds."
            )


@dataclass
class Warp:
    artwork: np.ndarray
    mask: np.ndarray
    source_crop: np.ndarray
    source: np.ndarray
    target: np.ndarray
    info: dict


class PlacementBoundaryError(ValueError):
    """The requested footprint extends outside the selected region."""


def warp(extraction, region, settings, editor_placement=None):
    if not hasattr(cv2, "createThinPlateSplineShapeTransformer"):
        raise ValueError(
            "Install only opencv-contrib-python==4.10.0.84 in this environment."
        )
    artwork, mask = extraction.artwork, extraction.mask
    if artwork.shape[:2] != mask.shape:
        raise ValueError("Tattoo artwork and foreground mask dimensions differ.")
    x0, y0, x1, y1 = bbox(mask)
    pad = max(3, round(0.04 * max(x1 - x0, y1 - y0)))
    x0, y0, x1, y1 = (
        max(0, x0 - pad),
        max(0, y0 - pad),
        min(mask.shape[1], x1 + pad),
        min(mask.shape[0], y1 + pad),
    )
    crop, cropped_mask = artwork[y0:y1, x0:x1], mask[y0:y1, x0:x1]
    if settings.mirrored:
        crop = cv2.flip(crop, 1)
        cropped_mask = cv2.flip(cropped_mask, 1)
    grid_size = int(CONFIG["grid_size"])
    src = generate_tattoo_control_points(cropped_mask, grid_size)
    if editor_placement is None:
        dst = make_grid(src, region, settings, grid_size)
    else:
        center, photo_short_side = editor_placement
        scale = settings.size * photo_short_side / max(cropped_mask.shape)
        midpoint = (np.array(cropped_mask.shape[::-1]) - 1) / 2
        dst = ((src - midpoint) @ rotation(settings.rotation).T * scale + center).astype(np.float32)
        if region.label == "Back":
            guided = generate_back_guided_control_points(
                dst, back_guides(region.polygon), region.polygon, 512, 512
            )
            # Keep the editor footprint fixed while bending the interior mesh.
            dst.reshape(grid_size, grid_size, 2)[1:-1, 1:-1] = guided.reshape(
                grid_size, grid_size, 2
            )[1:-1, 1:-1]
    validate_grids(src, dst, grid_size)
    if np.any(dst < 0) or np.any(dst > 511):
        raise ValueError(
            "Tattoo control points cross the canvas. Reduce the offset or size."
        )
    if any(
        cv2.pointPolygonTest(region.polygon, tuple(map(float, p)), True) < -0.5
        for p in dst
    ):
        raise PlacementBoundaryError(
            "Control points cross the placement boundary and risk clipping. Reduce the size or offset."
        )
    h, w = cropped_mask.shape
    canvas = np.zeros((512, 512, 3), np.uint8)
    coverage = np.zeros((512, 512), np.uint8)
    canvas[:h, :w], coverage[:h, :w] = crop, cropped_mask
    transform = cv2.createThinPlateSplineShapeTransformer()
    matches = [cv2.DMatch(i, i, 0.0) for i in range(len(src))]
    transform.estimateTransformation(dst[None], src[None], matches)

    def mapped(points):
        return transform.applyTransformation(
            np.ascontiguousarray(points.reshape(1, -1, 2), np.float32)
        )[1].reshape(-1, 2)

    max_error = float(np.linalg.norm(mapped(dst) - src, axis=1).max())
    if not np.isfinite(max_error) or max_error > 1.5:
        raise ValueError(
            f"Inverse TPS control error exceeds tolerance ({max_error:.2f} px). Enlarge the placement."
        )
    # Evaluate local Jacobians between control points, including in curved cells.
    nodes = dst.reshape(grid_size, grid_size, 2)
    mids = (
        (nodes[:-1, :-1] + nodes[1:, 1:] + nodes[:-1, 1:] + nodes[1:, :-1]) / 4
    ).reshape(-1, 2)
    origin = mapped(mids)
    jac = cross(mapped(mids + [0.5, 0]) - origin, mapped(mids + [0, 0.5]) - origin) * 4
    if not np.isfinite(jac).all() or jac.min() <= 0 or jac.max() / jac.min() > 30:
        raise ValueError(
            "Inverse TPS folds or varies excessively between nodes. Adjust the placement."
        )
    warped = transform.warpImage(
        canvas, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0
    )
    binary = transform.warpImage(
        coverage, flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0
    )
    allowed = region.mask
    clipped = cv2.bitwise_and(binary, allowed)
    count = int(np.count_nonzero(clipped))
    if count < 5:
        raise ValueError(
            "The warped mask is empty or too small. Increase size or move it inside the region."
        )
    retained = count / max(1, np.count_nonzero(binary))
    expected = np.count_nonzero(cropped_mask) / np.median(jac)
    area_ratio = float(count / max(1, expected))
    if retained < 0.90 or not 0.45 <= area_ratio <= 1.8:
        raise ValueError(
            f"Excessive clipping or distortion ({retained:.0%} retained, area ratio {area_ratio:.2f}). Adjust size or position."
        )
    feathered = cv2.bitwise_and(cv2.GaussianBlur(clipped, (5, 5), 0), allowed)
    return Warp(
        warped,
        feathered,
        crop,
        src,
        dst,
        dict(
            source_crop_xyxy=[x0, y0, x1, y1],
            max_control_error_px=max_error,
            inverse_jacobian_range=[float(jac.min()), float(jac.max())],
            foreground_retained=retained,
            area_ratio=area_ratio,
            foreground_pixels=count,
            boundary_violations=int(np.count_nonzero(feathered[allowed == 0])),
            back_guide_source=(
                (
                    "user-boundary geometric proxies"
                    if settings.assisted
                    else "torso-contour geometric proxies"
                )
                if region.label == "Back"
                else None
            ),
        ),
    )


def composite(body, warped, ink):
    darkness = (
        1 - cv2.cvtColor(warped.artwork, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    )
    strength = darkness * (warped.mask.astype(np.float32) / 255.0) * ink
    return np.clip(body.astype(np.float32) * (1 - strength[:, :, None]), 0, 255).astype(
        np.uint8
    )
