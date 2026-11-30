import numpy as np

from pipeline.studio_render import integrate, prepare
from hashlib import sha256


def test_rasterized_svg_preserves_aspect_and_alpha():
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 40"><circle cx="40" cy="20" r="15"/></svg>'
    p = prepare(sha256(svg).hexdigest(), True, svg)
    assert p.oriented_size == (1024, 512) and p.alpha is not None


def test_refinement_preserves_every_pixel_outside_feathered_mask():
    base = np.full((48, 48, 3), [169, 132, 105], np.uint8)
    mask = np.zeros((48, 48), np.uint8)
    mask[14:34, 17:30] = 160
    full = base.copy()
    full[mask > 0] //= 2
    raw = np.full((256, 256, 3), [230, 100, 105], np.uint8)
    raw[65:192, 80:175] //= 2
    out = integrate(base, full, mask, raw, {"crop_xyxy": [4, 4, 44, 44]}, 0.9)
    assert np.array_equal(out[mask == 0], base[mask == 0])
    assert np.any(out[mask > 0] != base[mask > 0])
    assert np.array_equal(
        integrate(base, full, mask, raw, {"crop_xyxy": [4, 4, 44, 44]}, 0), base
    )
