"""The Studio submits a draft to inference only on Generate."""

from uuid import uuid4
import streamlit as st

from ui.styles import theme_css
from ui.studio import heading, footer, WORDMARK
from ui.studio_media import live

st.set_page_config(
    page_title="IMPRINT. Tattoo preview studio",
    layout="wide",
    initial_sidebar_state="collapsed",
)
s = st.session_state
for key, value in dict(
    session=uuid4().hex,
    step="upload",
    dark_mode=st.query_params.get("theme") == "dark",
    body_rev=0,
    design_rev=0,
    part=None,
    body=None,
    design=None,
).items():
    s.setdefault(key, value)
st.html(theme_css(s.dark_mode))

def research():
    from ui.research import research_page

    research_page(dark=s.dark_mode, key="research-page", default=None)


def about():
    from ui.about import about_page

    event = about_page(dark=s.dark_mode, key="about-page", default=None)
    if (event and event.get("action") == "navigate" and event.get("page") == "studio"
            and event.get("id") != s.get("last_page_navigation")):
        s.last_page_navigation = event["id"]
        st.switch_page(pages["studio"])


pages = {
    "studio": st.Page("ui/studio_workspace.py", title="Studio", default=True),
    "research": st.Page(research, title="Research"),
    "about": st.Page(about, title="About"),
}
current = st.navigation(list(pages.values()), position="hidden")
legacy = st.query_params.get("page")
if not current.url_path and legacy in ("research", "about"):
    st.switch_page(pages[legacy])

active = current.url_path or "studio"
if not s.get("opened") and (active == "studio" or s.get("replay_intro")):
    with st.container(key="intro"):
        if live(role="intro", wordmark=WORDMARK, replay=s.get("replay_intro", False), key="ink-intro", default=None):
            s.pop("replay_intro", None)
            s.opened = True
            st.rerun()
    st.stop()

s.opened = True
heading(active, pages)
current.run()
footer()
