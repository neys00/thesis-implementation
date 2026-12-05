import base64
from pathlib import Path
import streamlit as st

WORDMARK = base64.b64encode((Path(__file__).resolve().parents[1] / "static/wordmark.svg").read_bytes()).decode()


def switch_theme():
    st.session_state.dark_mode = not st.session_state.dark_mode
    st.query_params["theme"] = "dark" if st.session_state.dark_mode else "light"


def page_options(active, pages, mobile=False):
    key = "mobile_pages" if mobile else "desktop_pages"
    with st.container(key=key, horizontal=not mobile):
        for name, route in pages.items():
            if name == active:
                st.html(f'<span class="current-page" aria-current="page">{name.title()}</span>')
            else:
                st.page_link(route, label=name.title(), width="stretch" if mobile else "content")


def heading(active, pages, include_masthead=True):
    mark = "imprint-mark-dark.png" if st.session_state.dark_mode else "imprint-mark.png"
    with st.container(key="topbar"):
        st.html(
            f'<a id="page-top" class="brand-mark" href="./" aria-label="IMPRINT studio"><img src="app/static/{mark}" alt="IMPRINT"></a><span class="mobile-page-label">{active.title()}</span>'
        )
        page_options(active, pages)
        with st.container(key="nav_actions", horizontal=True):
            with st.container(key="mobile_menu"):
                with st.popover("Menu"):
                    page_options(active, pages, mobile=True)
            action = "Switch to light mode" if st.session_state.dark_mode else "Switch to dark mode"
            st.button(action, key="theme_button", help=action, on_click=switch_theme)
            with st.popover("Help"):
                if st.button("Replay introduction", key="guide_replay", help="Replay introduction"):
                    st.session_state.opened = False
                    st.session_state.replay_intro = True
                    st.rerun()
                st.html("""<section class="pipeline-guide" aria-labelledby="guide-title">
                  <header><h2 id="guide-title">How IMPRINT works</h2><p>Studio guide</p></header>
                  <ol>
                    <li><strong>Add a body photo</strong><span>Choose arm, leg or back.</span></li>
                    <li><strong>Upload a tattoo design</strong><span>Artwork is extracted automatically.</span></li>
                    <li><strong>Generate preview</strong><span>Confirm your placement, then generate the skin blend.</span></li>
                    <li><strong>Inspect &amp; adjust</strong><span>Compare both previews or edit size, rotation, placement and opacity.</span></li>
                    <li><strong>Download</strong><span>Save your preferred preview.</span></li>
                  </ol></section>""")
    if include_masthead:
        theme = "dark" if st.session_state.dark_mode else "light"
        title, description = {
            "studio": ("TATTOO PREVIEW SYSTEM", "Visualize, refine and compare tattoo results on your own skin."),
            "research": ("RESEARCH", "Explore the methods and findings behind the tattoo preview system."),
            "about": ("ABOUT IMPRINT", "See how the studio helps you preview ink before you commit."),
        }[active]
        st.html(f"""<header id="studio" class="masthead theme-{theme}">
          <h1><img src="data:image/svg+xml;base64,{WORDMARK}" alt="IMPRINT."></h1>
          <div class="mast-title"><strong>{title}</strong>
          <p>{description}</p></div></header>""")


def footer():
    st.html(f"""<footer class="imprint-foot">
      <div class="foot-brand">
        <img src="data:image/svg+xml;base64,{WORDMARK}" alt="IMPRINT." width="120" height="27">
        <span>TATTOO PREVIEW SYSTEM</span>
      </div>
    </footer>""")
