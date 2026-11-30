import base64
from io import BytesIO
from pathlib import Path
import streamlit as st
from PIL import Image
from streamlit.components.v1 import declare_component

live = declare_component(
    "imprint_studio", path=str(Path(__file__).parent / "live_studio")
)


@st.cache_data(show_spinner=False, max_entries=40)
def uri(image, thumb=False):
    im = Image.fromarray(image)
    if thumb:
        im.thumbnail((96, 96))
    buf = BytesIO()
    im.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


comparison_slider = declare_component(
    "imprint_compare", path=str(Path(__file__).parent / "comparison_editor")
)
