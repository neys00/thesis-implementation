"""Deployment-only placement proposals on the 512px body canvas."""

from dataclasses import dataclass, field

import cv2
import numpy as np

from models.model_loader import LOCK, load_model
from pipeline.preprocessing import bbox

REGIONS = ("Upper arm", "Forearm", "Thigh", "Lower leg", "Back")
SEGMENTS = (
    (11, 13, "Upper arm"),
    (12, 14, "Upper arm"),
    (13, 15, "Forearm"),
    (14, 16, "Forearm"),
    (23, 25, "Thigh"),
    (24, 26, "Thigh"),
    (25, 27, "Lower leg"),
    (26, 28, "Lower leg"),
)


@dataclass
class Region:
    label: str
    polygon: np.ndarray
    mask: np.ndarray
    angle: float
    method: str
    confidence: float | None
    automatic: bool
    side: str = ""


@dataclass
class Detection:
    regions: list = field(default_factory=list)
    landmarks: list = field(default_factory=list)
    person: np.ndarray | None = None
    warnings: list = field(default_factory=list)
    pose_ran: bool = False
    multiple: bool = False


def polygon_region(mask, label, angle, method, confidence=None, automatic=False, side=""):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    contour = max(contours, key=cv2.contourArea)
    if cv2.contourArea(contour) < 330:
        return None
    poly = cv2.approxPolyDP(contour, max(1.0, 0.006 * cv2.arcLength(contour, True)), True).reshape(
        -1, 2
    )
    if len(poly) < 3:
        return None
    allowed = np.zeros_like(mask)
    cv2.fillPoly(allowed, [poly], 255)
    return Region(
        label,
        poly.astype(np.float32),
        cv2.bitwise_and(mask, allowed),
        angle,
        method,
        confidence,
        automatic,
        side,
    )


def axis_angle(vector):
    dx, dy = vector
    return float((np.degrees(np.arctan2(-dx, dy)) + 90) % 180 - 90)


def cropped_contour(rgb, valid):
    # Estimate the actual background on the image perimeter. Admit a single elongated,
    # well-separated component. Its anatomy and bare skin still need user confirmation.
    x0, y0, x1, y1 = bbox(valid)
    lab = cv2.cvtColor(rgb[y0:y1, x0:x1], cv2.COLOR_RGB2LAB).astype(np.float32)
    edges = np.concatenate((lab[0], lab[-1], lab[:, 0], lab[:, -1]))
    base = np.median(edges, axis=0)
    d = np.linalg.norm(lab - base, axis=2)
    edge_d = np.linalg.norm(edges - base, axis=1)
    if np.mean(edge_d < 20) < 0.48:
        return None
    seg = (d > max(22.0, np.median(edge_d) * 2.5)).astype(np.uint8) * 255
    mask = np.zeros_like(valid)
    mask[y0:y1, x0:x1] = seg
    mask = cv2.morphologyEx(mask & valid, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    region = polygon_region(mask, "Unconfirmed limb", 0.0, "Cropped contour")
    if region is None:
        return None
    pts = np.column_stack(np.nonzero(region.mask)[::-1])
    eigen, axes = np.linalg.eigh(np.cov(pts.T))
    ratio = len(pts) / np.count_nonzero(valid)
    if eigen[1] < 2.2 * eigen[0] or not 0.04 < ratio < 0.82 or len(pts) < 0.72 * np.count_nonzero(mask):
        return None
    region.angle = axis_angle(axes[:, 1])
    # A bent limb can have its bounding-box center in the background. Restrict
    # the proposed polygon to an observed, continuous stretch of its interior.
    padded = np.pad(region.mask, 1)
    distance = cv2.distanceTransform(padded, cv2.DIST_L2, 5)[1:-1, 1:-1]
    cy, cx = np.unravel_index(distance.argmax(), distance.shape)
    radius = distance[cy, cx]
    if radius < 7:
        return None
    near = pts[np.linalg.norm(pts - [cx, cy], axis=1) <= 2.5 * radius]
    _, local_axes = np.linalg.eigh(np.cov(near.T))
    along, across = local_axes[:, 1], local_axes[:, 0]
    center = np.array([cx, cy])
    rect = np.array(
        [
            center + s * 1.6 * radius * along + t * 0.78 * radius * across
            for s, t in ((-1, -1), (-1, 1), (1, 1), (1, -1))
        ]
    )
    window = np.zeros_like(valid)
    cv2.fillPoly(window, [np.rint(rect).astype(np.int32)], 255)
    patch = polygon_region(region.mask & window, region.label, axis_angle(along), region.method)
    if patch is not None:
        return patch
    return region


def pose_regions(rgb, valid, result, detection):
    lm = result.pose_landmarks[0]
    points = np.array([(p.x * 512, p.y * 512) for p in lm], np.float32)
    visibility = np.array([min(p.visibility, p.presence) for p in lm])
    detection.landmarks = [
        dict(
            index=i,
            x=float(p[0]),
            y=float(p[1]),
            visibility=float(lm[i].visibility),
            presence=float(lm[i].presence),
        )
        for i, p in enumerate(points)
    ]
    if not result.segmentation_masks:
        return
    person = (result.segmentation_masks[0].numpy_view() > 0.70).astype(np.uint8) * 255 & valid
    detection.person = person
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    # Use an observed cheek sample between nose and ear as subject-specific chroma.
    # No reliable facial sample -> proposals require explicit skin confirmation.
    samples = []
    for ear in (7, 8):
        if min(visibility[0], visibility[ear]) < 0.75:
            continue
        cheek = 0.57 * points[0] + 0.43 * points[ear]
        cx, cy = np.rint(cheek).astype(int)
        if 3 <= cx < 509 and 3 <= cy < 509 and person[cy, cx]:
            samples.extend(lab[cy - 2 : cy + 3, cx - 2 : cx + 3, 1:].reshape(-1, 2))
    skin = None
    if samples:
        chroma = np.median(samples, axis=0)
        if (
            np.linalg.norm(chroma - 128) > 5
            and np.median(np.linalg.norm(samples - chroma, axis=1)) < 10
        ):
            skin = np.linalg.norm(lab[:, :, 1:] - chroma, axis=2) < 17
    for i, j, label in SEGMENTS:
        conf = float(min(visibility[i], visibility[j]))
        delta = points[j] - points[i]
        length = np.linalg.norm(delta)
        if conf < 0.65 or length < 38:
            continue
        geom = np.zeros_like(valid)
        width = 0.30 if label == "Thigh" else 0.24
        ends = np.rint([points[i] + 0.18 * delta, points[j] - 0.18 * delta]).astype(int)
        cv2.line(geom, tuple(ends[0]), tuple(ends[1]), 255, max(12, round(width * length)))
        candidate = geom & person
        if np.count_nonzero(candidate) < 0.75 * np.count_nonzero(geom):
            continue
        corroborated = skin is not None and np.count_nonzero(
            candidate.astype(bool) & skin
        ) > 0.82 * np.count_nonzero(candidate)
        if corroborated:
            candidate = candidate * skin
        region = polygon_region(
            candidate,
            label,
            axis_angle(delta),
            "Pose + person contour",
            conf,
            corroborated,
            "Left" if i % 2 else "Right",
        )
        if region:
            detection.regions.append(region)
    joints = [11, 12, 24, 23]
    if min(visibility[joints]) > 0.65:
        pts = points[joints]
        pts = pts.mean(axis=0) + 0.78 * (pts - pts.mean(axis=0))
        geom = np.zeros_like(valid)
        cv2.fillPoly(geom, [np.rint(pts).astype(np.int32)], 255)
        region = polygon_region(
            geom & person,
            "Back",
            axis_angle(pts[2:].mean(0) - pts[:2].mean(0)),
            "Confirmed torso + contour guides",
            float(min(visibility[joints])),
        )
        if region:
            detection.regions.append(region)


def detect(rgb, valid, actual, version):
    detection = Detection()
    try:
        import mediapipe as mp

        detector = load_model("pose", actual, "cpu", version)
        with LOCK:
            result = detector.detect(
                mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
            )
            detection.pose_ran = True
            if len(result.pose_landmarks) > 1:
                detection.multiple = True
                detection.warnings.append(
                    "Multiple people detected. Crop to one subject or use assisted boundaries."
                )
            elif result.pose_landmarks:
                pose_regions(rgb, valid, result, detection)
    except (RuntimeError, ValueError, OSError, ImportError) as exc:
        detection.warnings.append(f"Pose unavailable. {exc}")
    if not detection.regions and not detection.multiple:
        region = cropped_contour(rgb, valid)
        if region:
            detection.regions.append(region)
    return detection


def select(detection, valid, settings, aspect=1.0):
    label = settings.region
    aliases = {
        "Arm": ("Upper arm", "Forearm"),
        "Leg": ("Thigh", "Lower leg"),
    }
    if settings.assisted:
        if label not in REGIONS:
            raise ValueError(
                "Choose the body region you can identify, then apply the assisted boundaries."
            )
        l, t, r, b = (round(n * 511 / 100) for n in settings.bounds)
        if r - l < 12 or b - t < 12:
            raise ValueError("Widen the assisted boundaries to at least 12 pixels per side.")
        mask = np.zeros_like(valid)
        mask[t : b + 1, l : r + 1] = 255
        region = polygon_region(mask & valid, label, 0.0, "User-defined bare-skin bounds")
        if region is None:
            raise ValueError("Place the assisted rectangle inside the photograph.")
        return region
    candidates = detection.regions
    if settings.proposal_index is not None:
        if not 0 <= settings.proposal_index < len(candidates):
            raise ValueError(
                "The selected outline is unavailable. Choose a new placement on the photo."
            )
        candidates = [candidates[settings.proposal_index]]
    accepted_labels = aliases.get(label, (label,))
    options = [
        r
        for r in candidates
        if (
            r.automatic
            if label == "Automatic"
            else r.label in accepted_labels
            or (r.label == "Unconfirmed limb" and label != "Back")
        )
    ]
    if label == "Back":
        options = [r for r in options if r.label == "Back"]
    if not options:
        raise ValueError(
            "Confirm visible bare skin and the body region in Placement. If there is no matching contour, set assisted boundaries."
        )

    def fit_score(r):
        (_, _), (w, h), _ = cv2.minAreaRect(r.polygon)
        long, short = max(w, h), max(1, min(w, h))
        return min(short / max(aspect, 0.01), long) ** 2 * aspect * (r.confidence or 1.0)

    r = max(options, key=fit_score)
    if r.label == "Unconfirmed limb":
        return Region(label, r.polygon, r.mask, r.angle, "Confirmed cropped contour", None, False)
    return r
