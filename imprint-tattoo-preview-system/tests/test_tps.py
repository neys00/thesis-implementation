from dataclasses import replace
import json
import numpy as np
import pytest

from models.phase2_tps import parse_cvat_point_string
from pipeline.body_detection import Detection, select
from pipeline.preprocessing import decode, body_canvas
from pipeline.tattoo_extraction import extract
from pipeline.tps_warping import warp, validate_grids, composite
from scripts.prepare_tps import ORIGINAL, MODULE, MANIFEST, extract as extract_original, digest


def test_original_extraction():
    manifest = json.loads(MANIFEST.read_text())
    assert len(manifest["functions"]) == 10
    assert digest(MODULE.read_bytes().replace(b"\r\n", b"\n")) == manifest["module_sha256"]
    if ORIGINAL.is_file():
        content, record = extract_original(ORIGINAL)
        assert record == manifest and digest(content) == manifest["module_sha256"]
    assert np.array_equal(parse_cvat_point_string("1,2;3,4"), [[1, 2], [3, 4]])


def test_unreviewed_notebook_never_executes(tmp_path):
    file = tmp_path / "other.ipynb"
    file.write_text('{"cells":[]}')
    with pytest.raises(ValueError, match="SHA-256"):
        extract_original(file)


@pytest.mark.parametrize("label,angle", [("Forearm", 0), ("Upper arm", 35), ("Back", -12)])
def test_inverse_tps_alignment_clip_and_ink(body, design, assisted, label, angle):
    bg, valid = body_canvas(decode(body))
    ink = extract(decode(design), "Automatic", 0.5, "unused", "test")
    settings = replace(assisted, region=label, rotation=angle, size=0.67)
    region = select(Detection(), valid, settings)
    w = warp(ink, region, settings)
    assert w.source.shape == w.target.shape == (49, 2)
    assert w.info["max_control_error_px"] < 1.5 and w.info["inverse_jacobian_range"][0] > 0
    assert w.info["foreground_retained"] > 0.90 and np.all(w.mask[region.mask == 0] == 0)
    center = w.mask >= 240
    assert np.mean(w.artwork[center]) < 75
    result = composite(bg, w, 0.95)
    assert np.array_equal(result[w.mask == 0], bg[w.mask == 0])
    assert (result <= bg).all() and result[center].mean() < bg[center].mean()
    assert np.array_equal(bg, composite(bg, w, 0))


def test_collapsed_grids_and_excessive_clipping(body, design, assisted):
    with pytest.raises(ValueError, match="collapsed"):
        validate_grids(np.ones((49, 2)), np.ones((49, 2)))
    bg, valid = body_canvas(decode(body))
    region = select(Detection(), valid, assisted)
    ink = extract(decode(design), "Alpha", 0.5, "unused", "test")
    with pytest.raises(ValueError, match="clipping|empty|cross"):
        warp(ink, region, replace(assisted, x=100))
