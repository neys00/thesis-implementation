import base64
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image, ImageOps
from streamlit.components.v1 import declare_component

from ui.studio_media import design_tokens

_COMPONENT = declare_component("imprint_about", path=str(Path(__file__).parent / "about"))
_SAMPLES = Path(__file__).parent / "samples"


@st.cache_data(show_spinner=False)
def _sample_images():
    with Image.open(_SAMPLES / "body.png") as source:
        photo = source.convert("RGB")
        photo.thumbnail((720, 720))
        photo_buffer = BytesIO()
        photo.save(photo_buffer, format="JPEG", quality=86, optimize=True)
    with Image.open(_SAMPLES / "design.png") as source:
        artwork = source.convert("RGBA")
        artwork.thumbnail((360, 360))
        artwork.putalpha(ImageOps.invert(artwork.convert("L")))
        art_buffer = BytesIO()
        artwork.save(art_buffer, format="PNG", optimize=True)
    photo_uri = "data:image/jpeg;base64," + base64.b64encode(photo_buffer.getvalue()).decode()
    art_uri = "data:image/png;base64," + base64.b64encode(art_buffer.getvalue()).decode()
    return photo_uri, art_uri


def about_page(**kwargs):
    photo, artwork = _sample_images()
    return _COMPONENT(photo=photo, artwork=artwork, tokens=design_tokens(), **kwargs)
