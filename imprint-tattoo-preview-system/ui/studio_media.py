import base64
from io import BytesIO
from pathlib import Path
import streamlit as st
from PIL import Image
from streamlit.components.v1 import declare_component

_live = declare_component(
    "imprint_studio", path=str(Path(__file__).parent / "live_studio")
)


@st.cache_data(show_spinner=False, max_entries=40)
def uri(image, thumb=False, display_photo=False):
    im = Image.fromarray(image)
    if thumb:
        im.thumbnail((384, 384))
    buf = BytesIO()
    if display_photo:
        im.save(buf, format="JPEG", quality=92)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    im.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


_comparison_slider = declare_component(
    "imprint_compare", path=str(Path(__file__).parent / "comparison_editor")
)

# Streamlit serves arbitrary static extensions as plain text. Supply trusted local
# CSS to both iframe documents through their existing render messages.
def design_tokens():
    return (Path(__file__).resolve().parents[1] / "static/studio-tokens.css").read_text(encoding="utf8")


def live(**kwargs):
    return _live(tokens=design_tokens(), **kwargs)


def comparison_slider(**kwargs):
    return _comparison_slider(tokens=design_tokens(), **kwargs)
