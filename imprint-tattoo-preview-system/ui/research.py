import base64
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image
from streamlit.components.v1 import declare_component

from ui.research_content import RESEARCH_CONTENT
from ui.studio_media import design_tokens

_COMPONENT = declare_component(
    "imprint_research", path=str(Path(__file__).parent / "research")
)
_SAMPLES = Path(__file__).parent / "samples"


@st.cache_data(show_spinner=False)
def _demo_image():
    with Image.open(_SAMPLES / "body.png") as source:
        image = source.convert("RGB")
        image.thumbnail((360, 360))
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=82, optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def research_page(**kwargs):
    return _COMPONENT(
        content=RESEARCH_CONTENT,
        demo_image=_demo_image(),
        tokens=design_tokens(),
        **kwargs,
    )
