import math
import numpy as np
import pytest
import torch
from PIL import Image
from pipeline.cyclegan_inference import frame, normalize, denormalize
from pipeline.settings import CONFIG, implementation_id
from models.model_loader import check_file, identity, infer


def test_original_framing_reflect_and_mask_padding():
    rng = np.random.default_rng(12)
    rgb = rng.integers(0, 256, (90, 100, 3), dtype=np.uint8)
    mask = np.zeros((90, 100), np.uint8)
    mask[:24, :25] = 255
    mask[24:26, :25] = 67
    crop, small, info = frame(rgb, mask)
    side = math.ceil(25 / CONFIG["target_occupancy"])
    l, t, r, b = info["crop_xyxy"]
    assert r - l == b - t == side and info["mask_bbox"] == [0, 0, 25, 24]
    expected = np.pad(rgb, ((-t, 0), (-l, 0), (0, 0)), mode="reflect")[:side, :side]
    expected = np.asarray(Image.fromarray(expected).resize((256, 256), Image.Resampling.LANCZOS))
    assert np.array_equal(crop, expected)
    assert small[0, 0] == 0 and set(np.unique(small)) == {0, 255}
    assert np.array_equal(denormalize(normalize(crop)), crop)


def test_missing_wrong_and_empty():
    with pytest.raises(ValueError, match="Missing"):
        check_file("cyclegan", "missing")
    with pytest.raises(ValueError, match="SHA-256"):
        check_file("unet", "wrong")
    with pytest.raises(ValueError):
        frame(np.zeros((32, 32, 3), np.uint8), np.zeros((32, 32), np.uint8))


@pytest.mark.parametrize("name,side,channels", [("unet", 512, 1), ("cyclegan", 256, 3)])
def test_trained_forward(name, side, channels):
    if identity(name) == "missing":
        pytest.skip("Original checkpoint missing")
    out, used, _ = infer(
        name, torch.zeros((1, 3, side, side)), identity(name), implementation_id(), requested="cpu"
    )
    assert used == "cpu" and out.shape == (1, channels, side, side) and torch.isfinite(out).all()


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA device unavailable")
def test_gpu():
    for name, side in (("unet", 512), ("cyclegan", 256)):
        if identity(name) == "missing":
            pytest.skip("Original checkpoint missing")
        out, used, _ = infer(
            name, torch.zeros((1, 3, side, side)), identity(name), implementation_id(), requested="cuda"
        )
        assert used == "cuda" and torch.isfinite(out).all()
