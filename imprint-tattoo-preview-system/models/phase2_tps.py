"""Verbatim definitions from the reviewed Phase 2 notebook."""


import cv2
import numpy as np
from matplotlib.path import Path as PolygonPath


def generate_region_control_points(
    polygon_points,
    source_points,
    grid_size=3,
    fit_scale=0.90
):
    """Place a regular, tattoo-sized control grid inside the polygon. fit_scale is intentionally modest; it is not a fill-the-polygon scale."""
    polygon = np.asarray(polygon_points, dtype=np.float32)
    source = np.asarray(source_points, dtype=np.float32)

    if len(polygon) < 3:
        raise ValueError("The selected polygon has fewer than 3 points.")

    polygon_path = PolygonPath(polygon)

    min_x, min_y = polygon.min(axis=0)
    max_x, max_y = polygon.max(axis=0)

    source_w = float(source[:, 0].max() - source[:, 0].min())
    source_h = float(source[:, 1].max() - source[:, 1].min())

    if source_w <= 0 or source_h <= 0:
        raise ValueError("The tattoo source points have invalid dimensions.")

    region_w = max_x - min_x
    region_h = max_y - min_y
    aspect_ratio = source_w / source_h

    target_w = min(
        region_w * fit_scale,
        region_h * fit_scale * aspect_ratio
    )
    target_h = target_w / aspect_ratio

    # Search for the largest centered rectangle that fits
    # entirely inside the annotated polygon.
    center_x = (min_x + max_x) / 2
    center_y = (min_y + max_y) / 2

    for scale in np.linspace(1.0, 0.25, 31):
        width = target_w * scale
        height = target_h * scale

        xs = np.linspace(
            center_x - width / 2,
            center_x + width / 2,
            grid_size
        )
        ys = np.linspace(
            center_y - height / 2,
            center_y + height / 2,
            grid_size
        )

        xx, yy = np.meshgrid(xs, ys)
        points = np.column_stack([xx.ravel(), yy.ravel()])

        if np.all(polygon_path.contains_points(points, radius=0.5)):
            return points.astype(np.float32)

    raise ValueError(
        "Could not fit the control grid inside the polygon. "
        "Select a broader placement region in CVAT."
    )


def generate_tattoo_control_points(tattoo_mask, grid_size=3):
    """
    Generate evenly distributed control points from the
    tattoo mask's bounding box.

    tattoo_mask: Binary mask where the tattoo pixels are white.
    grid_size: Number of points along each dimension.
    Returns: Nx2 array of (x, y) control points.
    """
    mask = np.asarray(tattoo_mask)

    # Convert to grayscale if the mask is RGB
    if mask.ndim == 3:
        mask = cv2.cvtColor(mask, cv2.COLOR_RGB2GRAY)

    # Find the tattoo's foreground pixels
    ys, xs = np.where(mask > 0)

    if len(xs) == 0:
        raise ValueError(
            "The tattoo mask is empty. Check that the tattoo pixels "
            "are white (255) and the background is black (0)."
        )

    # Bounding box around the tattoo
    x_min, x_max = xs.min(), xs.max()
    y_min, y_max = ys.min(), ys.max()

    # Generate a grid of control points
    x_values = np.linspace(x_min, x_max, grid_size)
    y_values = np.linspace(y_min, y_max, grid_size)

    points = np.array(
        [(x, y) for y in y_values for x in x_values],
        dtype=np.float32
    )

    return points


def parse_polygon_points(points_string):
    """
    Convert CVAT polygon points into an Nx2 NumPy array.

    Example input:
        '100.5,200.0;150.0,210.0;160.0,260.0'
    """
    if not points_string:
        raise ValueError("The selected polygon has no points.")

    points = []

    for pair in points_string.strip().split(";"):
        pair = pair.strip()

        if not pair:
            continue

        coordinates = pair.split(",")

        if len(coordinates) != 2:
            raise ValueError(
                f"Invalid polygon coordinate pair: {pair}"
            )

        x, y = map(float, coordinates)
        points.append([x, y])

    if len(points) < 3:
        raise ValueError(
            f"A polygon needs at least 3 points; found {len(points)}."
        )

    return np.asarray(points, dtype=np.float32)


def parse_cvat_point_string(points_string):
    if not points_string:
        return np.empty((0, 2), dtype=np.float32)
    coords = []
    for pair in points_string.strip().split(";"):
        xy = pair.strip().split(",")
        if len(xy) == 2:
            try:
                coords.append([float(xy[0]), float(xy[1])])
            except ValueError:
                pass
    return np.asarray(coords, dtype=np.float32).reshape(-1, 2)


def get_point_guides(image_items):
    """Keep each CVAT points shape separate (especially horizontal curves)."""
    guides = {}
    for item in image_items:
        for shape in item.findall("points"):
            label = (shape.get("label") or "").strip().lower()
            pts = parse_cvat_point_string(shape.get("points", ""))
            if label and len(pts):
                guides.setdefault(label, []).append(pts)
    return guides


def scale_points_to_image(points, xml_item, image_width, image_height):
    """Scale annotation coordinates from XML image dimensions to loaded image size."""
    pts = np.asarray(points, dtype=np.float32).copy()
    xml_w, xml_h = float(xml_item.get("width") or image_width), float(xml_item.get("height") or image_height)
    if xml_w > 0 and xml_h > 0:
        pts[:, 0] *= image_width / xml_w
        pts[:, 1] *= image_height / xml_h
    return pts


def scaled_guides(image_items, image_width, image_height):
    out = {}
    for item in image_items:
        for shape in item.findall("points"):
            label = (shape.get("label") or "").strip().lower()
            pts = parse_cvat_point_string(shape.get("points", ""))
            if label and len(pts):
                out.setdefault(label, []).append(
                    scale_points_to_image(pts, item, image_width, image_height)
                )
    return out


def _curve_at_y(curve, y):
    """Interpolate x positions along one curve; no extrapolation."""
    p = np.asarray(curve, dtype=np.float32)
    if len(p) < 2:
        return None
    # sort by y for near-vertical curves, x for mostly-horizontal curves is handled elsewhere
    order = np.argsort(p[:, 1])
    ys, xs = p[order, 1], p[order, 0]
    uy = np.unique(ys)
    if len(uy) < 2 or y < uy.min() or y > uy.max():
        return None
    ux = np.array([xs[ys == yy].mean() for yy in uy], dtype=np.float32)
    return float(np.interp(y, uy, ux))


def _horizontal_curve_x(curve, x_values):
    """Return y(x) from one individual horizontal curve, if possible."""
    p = np.asarray(curve, dtype=np.float32)
    if len(p) < 2:
        return None
    order = np.argsort(p[:, 0])
    xs, ys = p[order, 0], p[order, 1]
    ux = np.unique(xs)
    if len(ux) < 2 or np.any(x_values < ux.min()) or np.any(x_values > ux.max()):
        return None
    uy = np.array([ys[xs == xx].mean() for xx in ux], dtype=np.float32)
    return np.interp(x_values, ux, uy).astype(np.float32)


def generate_back_guided_control_points(base_points, image_items, polygon_points,
                                        image_width, image_height):
    """
    Apply LOCAL, bounded curvature to the tattoo-sized target mesh.

    Important: guide curves are not destinations that the tattoo must reach.
    The initial target grid defines tattoo size and placement. Guides only add
    small, smooth displacements where they overlap/are near that footprint.
    No row is rescaled to the outer contours and no guide is extrapolated.
    """
    base = np.asarray(base_points, dtype=np.float32).copy()
    polygon = np.asarray(polygon_points, dtype=np.float32)
    n = int(round(np.sqrt(len(base))))
    if n*n != len(base) or n < 3:
        print("Back guide status: expected a square target grid; using base grid.")
        return base

    guides = scaled_guides(image_items, image_width, image_height)
    poly_path = PolygonPath(polygon)
    original = base.reshape(n, n, 2).copy()
    mesh = original.copy()

    def curves_matching(*needles):
        return [curve for label, curves in guides.items()
                if any(k in label for k in needles) for curve in curves]

    spine_curves = curves_matching("spine center", "spine_center", "spine")
    inner_left = curves_matching("left inner", "left_inner", "inner left", "inner_left")
    inner_right = curves_matching("right inner", "right_inner", "inner right", "inner_right")
    outer_left = curves_matching("left outer", "left_outer", "outer left", "outer_left")
    outer_right = curves_matching("right outer", "right_outer", "outer right", "outer_right")
    horizontal = [curve for label, curves in guides.items()
                  if "horizontal curve" in label or "horizontal_curve" in label
                  or label == "horizontal" for curve in curves]

    # Scale displacement by the tattoo mesh spacing, not by the full back region.
    spacing_x = max(1.0, float(np.ptp(original[:, :, 0])) / max(1, n-1))
    spacing_y = max(1.0, float(np.ptp(original[:, :, 1])) / max(1, n-1))
    max_dx = 0.18 * spacing_x
    max_dy = 0.18 * spacing_y

    # Only deform points near a guide's actual annotated extent. Influence fades
    # smoothly with distance; guides outside the tattoo footprint have no effect.
    for r in range(n):
        for c in range(n):
            x, y = original[r, c]
            dx_terms, dy_terms = [], []

            # Spine center: gentle central bend; do not move the whole grid to it.
            for curve in spine_curves:
                gx = _curve_at_y(curve, float(y))
                if gx is not None:
                    # Influence is strongest near the center column and decays to edges.
                    center_weight = np.exp(-((c - (n-1)/2) / max(1.0, n/3))**2)
                    dx_terms.append(np.clip(gx - x, -max_dx, max_dx) * center_weight)

            # Each horizontal curve remains independent; only apply near its own y level.
            for curve in horizontal:
                curve_y = _horizontal_curve_x(curve, np.array([x], dtype=np.float32))
                if curve_y is not None:
                    dist = abs(float(curve_y[0]) - float(y))
                    weight = np.exp(-0.5 * (dist / max(1.0, spacing_y*1.25))**2)
                    dy_terms.append(np.clip(float(curve_y[0]) - y, -max_dy, max_dy) * weight)

            # Inner contours gently influence nearby mesh points only; no forcing to contour.
            for curves, side in ((inner_left, "left"), (inner_right, "right")):
                vals = [_curve_at_y(curve, float(y)) for curve in curves]
                vals = [v for v in vals if v is not None]
                if vals:
                    gx = max(vals) if side == "left" else min(vals)
                    dist = abs(float(gx) - float(x))
                    weight = np.exp(-0.5 * (dist / max(1.0, spacing_x*1.5))**2)
                    dx_terms.append(np.clip(gx - x, -max_dx, max_dx) * weight * 0.25)

            # Outer contours are soft guards, not destinations. Only prevent a node
            # from crossing a contour if it is already very close to that boundary.
            lx = [v for curve in outer_left if (v := _curve_at_y(curve, float(y))) is not None]
            rx = [v for curve in outer_right if (v := _curve_at_y(curve, float(y))) is not None]
            if lx:
                left_edge = max(lx)
                if x < left_edge and abs(x-left_edge) < spacing_x:
                    dx_terms.append(np.clip(left_edge-x, 0, max_dx) * 0.35)
            if rx:
                right_edge = min(rx)
                if x > right_edge and abs(x-right_edge) < spacing_x:
                    dx_terms.append(-np.clip(x-right_edge, 0, max_dx) * 0.35)

            mesh[r, c, 0] = x + (float(np.mean(dx_terms)) if dx_terms else 0.0)
            mesh[r, c, 1] = y + (float(np.mean(dy_terms)) if dy_terms else 0.0)

    candidate = mesh.reshape(-1, 2)
    # Keep the grid in the selected polygon. If a local displacement exits it,
    # reduce the deformation; never enlarge the tattoo to fill the polygon.
    for blend in (1.0, 0.75, 0.5, 0.25, 0.0):
        trial = original.reshape(-1, 2) + blend * (candidate - original.reshape(-1, 2))
        if np.all(poly_path.contains_points(trial, radius=0.25)):
            print(
                "BACK GUIDE STATUS: localized bounded curvature applied "
                f"(blend={blend:.2f}); horizontal curves kept separate={len(horizontal)}, "
                f"spine={bool(spine_curves)}, inner L/R={bool(inner_left)}/{bool(inner_right)}, "
                f"outer L/R={bool(outer_left)}/{bool(outer_right)}. "
                "Guides do not set tattoo size."
            )
            return trial.astype(np.float32)

    print("BACK GUIDE STATUS: local deformation skipped to preserve placement and size.")
    return base
