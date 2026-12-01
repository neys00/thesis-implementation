from pathlib import Path

from streamlit.components.v1 import declare_component

from ui.research_content import RESEARCH_CONTENT
from ui.studio_media import design_tokens

_COMPONENT = declare_component(
    "imprint_research", path=str(Path(__file__).parent / "research")
)
def research_page(**kwargs):
    return _COMPONENT(
        content=RESEARCH_CONTENT,
        tokens=design_tokens(),
        **kwargs,
    )
