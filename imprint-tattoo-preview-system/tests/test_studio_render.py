import numpy as np
import pytest
from concurrent.futures import Future
from io import BytesIO
from PIL import Image

from pipeline.studio_render import integrate, prepare
from hashlib import sha256


def test_studio_contour_to_download(body, design, monkeypatch):
    from pipeline import studio_render as studio
    from pipeline.body_detection import Detection, polygon_region

    photo = prepare("studio-test-body", False, body)
    drawing = prepare("studio-test-art", False, design)
    ink = studio.artwork("studio-test-art", drawing)
    contour = np.zeros((512, 512), np.uint8)
    contour[45:465, 145:325] = 255
    region = polygon_region(contour, "Forearm", 0, "fixture", 1, True)
    monkeypatch.setattr(studio, "_placement_detection", lambda *args: Detection(regions=[region]))
    placement = (.46, .5, .30, 0, .9)
    ready = studio.placed_composite("studio-test-body", "studio-test-art", "Arm", placement, photo, ink)
    assert ready[1].mask.any() and not ready[1].mask[contour == 0].any()
    assert ready[1].info["placement_method"] == "fixture"
    for size, method in ((.24, "fixture"), (.6, "Photo placement")):
        _, warp, _, _ = studio.placed_composite(
            "studio-test-body", "studio-test-art", "Arm", (.46, .5, size, 24, .9), photo, ink
        )
        assert warp.info["placement_method"] == method
        edge = np.linalg.norm(warp.target[-1] - warp.target[0])
        source_edge = np.linalg.norm(warp.source[-1] - warp.source[0])
        assert edge / source_edge == pytest.approx(size * 512 / max(studio.cropped_art(ink).shape[:2]))
    for part in ("Arm", "Back", "Leg"):
        cropped = studio.placed_composite(
            "studio-test-body", "studio-test-art", part, (.75, .5, .23, 12, .9), photo, ink
        )
        assert cropped[1].mask.any()
        assert cropped[1].info["placement_method"] == "Photo placement"
        assert cropped[1].info["back_guide_source"] is None
    with pytest.raises(ValueError, match="canvas|boundary"):
        studio.placed_composite(
            "studio-test-body", "studio-test-art", "Back", (0, 0, .5, 0, .9), photo, ink
        )
    future = Future()
    future.set_result(ink)
    images, mask, warning, geometry = studio.generate(
        "studio-test-body", "studio-test-art", "Arm", placement, photo, future, lambda _: None, ready
    )
    choice = "TPS"
    if studio.identity("cyclegan") != "missing":
        assert warning is None and "Refined" in images
        choice = "Refined"
    native = BytesIO()
    Image.open(BytesIO(body)).resize((768, 768)).save(native, format="PNG")
    exported = np.asarray(Image.open(BytesIO(studio.full_export(native.getvalue(), images, mask, choice, geometry))))
    assert exported.shape == (768, 768, 3)
    assert np.array_equal(exported[:, :180], np.asarray(Image.open(native))[:, :180])


def test_percentage_svg_requires_explicit_viewbox():
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="10mm"/>'
    with pytest.raises(ValueError, match="viewBox"):
        prepare(sha256(svg).hexdigest(), True, svg)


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


def test_dense_ink_retains_skin_texture_under_flat_model_output():
    skin = np.tile([100, 120], (32, 16)).astype(np.uint8)
    base = np.repeat(skin[:, :, None], 3, axis=2)
    full = np.zeros_like(base)
    mask = np.full(skin.shape, 255, np.uint8)
    raw = np.full_like(base, 80)
    result = integrate(base, full, mask, raw, raw, (0, 0, 32, 32), 1)
    texture_contrast = result[16, 15, 0].item() - result[16, 14, 0].item()
    assert texture_contrast > 10
    assert np.all(result < base)
