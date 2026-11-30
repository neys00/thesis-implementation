import numpy as np
import pytest
from pipeline.preprocessing import decode, body_canvas
from pipeline.body_detection import Detection, detect, cropped_contour, select
from pipeline.settings import Adjustments


def test_cropped_contour_needs_confirmation(body):
    rgb, valid = body_canvas(decode(body))
    region = cropped_contour(rgb, valid)
    assert region is not None and region.label == "Unconfirmed limb" and not region.automatic
    d = Detection(regions=[region])
    with pytest.raises(ValueError, match="Confirm"):
        select(d, valid, Adjustments())
    assert select(d, valid, Adjustments(region="Forearm")).method == "Confirmed cropped contour"
    with pytest.raises(ValueError):
        select(d, valid, Adjustments(region="Back"))


def test_no_fabricated_landmarks():
    canvas = np.zeros((512, 512, 3), np.uint8)
    valid = np.full(canvas.shape[:2], 255, np.uint8)
    d = detect(canvas, valid, "missing", "test")
    assert not d.regions and not d.landmarks and not d.pose_ran and d.warnings
    with pytest.raises(ValueError):
        select(d, valid, Adjustments())


def test_confirmation_uses_the_specific_outline_even_with_two_forearms():
    from pipeline.body_detection import polygon_region
    from ui.placement import placement_settings

    valid = np.full((512, 512), 255, np.uint8)
    regions = []
    for left, width, side in ((50, 110, "Left"), (330, 50, "Right")):
        mask = np.zeros_like(valid)
        mask[100:310, left : left + width] = 255
        regions.append(polygon_region(mask, "Forearm", 0, "Pose + person contour", side=side))
    settings = placement_settings(
        Adjustments(), {"region": "Forearm", "proposal": 1}, [{"label": r.label} for r in regions]
    )
    assert select(Detection(regions=regions), valid, settings) is regions[1]


def test_drawn_bounds_work_without_a_detected_anatomical_label(body, design, monkeypatch):
    from pipeline import orchestrator
    from ui.placement import placement_settings

    monkeypatch.setattr(orchestrator, "detect", lambda *args: Detection())
    monkeypatch.setattr(orchestrator, "identity", lambda name: "missing")
    cache = orchestrator.SessionCache()
    pending = orchestrator.process(body, design, Adjustments(), cache)
    assert "TPS preview" not in pending.images
    settings = placement_settings(Adjustments(), {"region": "Forearm", "bounds": [31, 15, 60, 80]}, [])
    result = orchestrator.process(body, design, settings, cache)
    changed = np.any(result.images["TPS preview"] != result.images["Body canvas"], axis=2)
    assert result.meta["ink_on_body"]["changed_pixels"] == np.count_nonzero(changed) > 0
    assert np.all(result.images["Placement region mask"][changed] == 255)
    assert result.meta["timings"]["Extract foreground"]["reused"]
    assert result.meta["timings"]["Detect placement"]["reused"]


def test_invisible_ink_is_identified(body, design, assisted, monkeypatch):
    from dataclasses import replace
    from pipeline import orchestrator

    monkeypatch.setattr(orchestrator, "identity", lambda name: "missing")
    result = orchestrator.process(body, design, replace(assisted, ink=0), orchestrator.SessionCache())
    assert result.meta["ink_on_body"] == {
        "changed_pixels": 0,
        "max_channel_change": 0,
        "bounds_xyxy": None,
    }
