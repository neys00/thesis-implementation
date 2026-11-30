import numpy as np
import pytest
from PIL import Image, ImageDraw

from conftest import encode
from pipeline.preprocessing import decode, body_canvas, bbox
from pipeline.tattoo_extraction import extract, plain_mask


def test_exif_and_letterbox():
    im = Image.new("RGB", (80, 40), "red")
    exif = Image.Exif()
    exif[274] = 6
    p = decode(encode(im, "JPEG", exif=exif))
    assert p.original_size == (80, 40) and p.oriented_size == (40, 80)
    canvas, valid = body_canvas(p)
    assert canvas.shape == (512, 512, 3) and bbox(valid) == (128, 0, 384, 512)


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"not an image",
        encode(Image.new("RGB", (20, 20)), "BMP"),
        encode(Image.new("RGB", (1, 8))),
        encode(Image.new("RGB", (20, 20)))[:35],
    ],
)
def test_bad_images(data):
    with pytest.raises(ValueError):
        decode(data)


def test_pixel_limit(monkeypatch):
    from pipeline.preprocessing import CONFIG

    monkeypatch.setitem(CONFIG, "max_pixels", 81)
    with pytest.raises(ValueError, match="dimensions"):
        decode(encode(Image.new("RGB", (10, 10))))


def test_alpha_disconnected_spaces(design):
    p = decode(design)
    item = extract(p, "Automatic", 0.5, "missing", "test")
    assert item.method == "Alpha" and set(np.unique(item.mask)) == {0, 255}
    assert item.mask[180, 180] == 0
    import cv2

    assert cv2.connectedComponents(item.mask)[0] == 3
    assert np.array_equal(item.mask > 0, p.alpha > 4)


def test_plain_polarity():
    image = Image.new("RGB", (160, 120), "white")
    ImageDraw.Draw(image).rectangle((35, 30, 90, 100), outline="black", width=8)
    item = extract(decode(encode(image)), "Automatic", 0.5, "missing", "test")
    assert item.method == "Plain background"
    assert item.mask[130, 120] == 255 and item.mask[182, 200] == 0 and item.mask[0, 0] == 0


def test_photo_and_empty():
    rng = np.random.default_rng(81)
    a = np.full((180, 180, 3), 248, np.uint8)
    a[30:155, 32:141] = rng.integers([90, 55, 40], [220, 160, 140], (125, 109, 3), dtype=np.uint8)
    assert plain_mask(a) is None
    with pytest.raises(ValueError, match="empty"):
        extract(
            decode(encode(Image.new("RGB", (40, 40), "white"))), "Automatic", 0.5, "missing", "test"
        )
