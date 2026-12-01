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
    bare = np.full_like(raw, [230, 100, 105])
    out = integrate(base, full, mask, raw, bare, [4, 4, 44, 44], 0.9)
    assert np.array_equal(out[mask == 0], base[mask == 0])
    assert np.any(out[mask > 0] != base[mask > 0])
    assert np.array_equal(
        integrate(base, full, mask, raw, bare, [4, 4, 44, 44], 0), base
    )


def test_refinement_responds_to_model_colour_and_preserves_open_spaces_in_ink():
    base = np.full((32, 32, 3), 160, np.uint8)
    mask = np.full((32, 32), 255, np.uint8)
    full = base.copy()
    full[4:28, 4:28] = 100
    full[12:20, 12:20] = base[12:20, 12:20]
    bare = np.full_like(base, 160)
    cool = np.full_like(base, [64, 80, 120])
    warm = cool[:, :, ::-1].copy()
    bounds = (0, 0, 32, 32)
    a = integrate(base, full, mask, cool, bare, bounds, 1)
    b = integrate(base, full, mask, warm, bare, bounds, 1)
    assert a[8, 8, 2] > a[8, 8, 0] and b[8, 8, 0] > b[8, 8, 2]
    assert np.array_equal(a[12:20, 12:20], base[12:20, 12:20])
