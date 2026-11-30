import io

import pytest
from PIL import Image, ImageDraw

from pipeline.settings import Adjustments


def encode(im, fmt="PNG", **kw):
    out = io.BytesIO()
    im.save(out, format=fmt, **kw)
    return out.getvalue()


@pytest.fixture
def design():
    image = Image.new("RGBA", (160, 120), (255, 255, 255, 0))
    pen = ImageDraw.Draw(image)
    pen.ellipse((22, 12, 94, 104), outline=(20, 20, 20, 255), width=8)
    pen.line((110, 17, 125, 90), fill=(0, 0, 0, 255), width=5)
    return encode(image)


@pytest.fixture
def body():
    im = Image.new("RGB", (512, 512), "#eeeeeb")
    ImageDraw.Draw(im).rounded_rectangle((145, -70, 325, 580), radius=55, fill=(170, 121, 95))
    return encode(im)


@pytest.fixture
def assisted():
    return Adjustments(assisted=True, region="Forearm", bounds=(31, 12, 61, 86), size=0.78)
