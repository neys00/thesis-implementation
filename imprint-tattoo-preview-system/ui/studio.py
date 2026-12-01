import base64
from pathlib import Path
import streamlit as st

WORDMARK = base64.b64encode((Path(__file__).resolve().parents[1] / "static/wordmark.svg").read_bytes()).decode()


def _page_url(page):
    theme = "dark" if st.session_state.dark_mode else "light"
    return f"?page={page}&theme={theme}"


def switch_theme():
    st.session_state.dark_mode = not st.session_state.dark_mode
    st.query_params["theme"] = "dark" if st.session_state.dark_mode else "light"


def heading(active="studio", include_masthead=True):
    studio_current = ' aria-current="page"' if active == "studio" else ""
    research_current = ' aria-current="page"' if active == "research" else ""
    about_current = ' aria-current="page"' if active == "about" else ""
    mark = "imprint-mark-dark.png" if st.session_state.dark_mode else "imprint-mark.png"
    with st.container(key="topbar"):
        st.html(
            f'<a class="brand-mark" href="{_page_url("studio")}" aria-label="IMPRINT studio"><img src="/app/static/{mark}" alt="IMPRINT"></a><span class="mobile-page-label">{active.title()}</span>'
        )
        st.html(
            '<nav class="top-links" aria-label="Main navigation">'
            f'<a href="{_page_url("studio")}"{studio_current}>Studio</a>'
            f'<a href="{_page_url("research")}"{research_current}>Research</a>'
            f'<a href="{_page_url("about")}"{about_current}>About</a></nav>'
        )
        with st.container(key="nav_actions", horizontal=True):
            action = "Switch to light mode" if st.session_state.dark_mode else "Switch to dark mode"
            with st.container(key="mobile_menu"):
                with st.popover("Menu"):
                    st.html(
                        '<nav class="mobile-pages" aria-label="Studio sections">'
                        f'<a href="{_page_url("studio")}"{studio_current}>Studio</a>'
                        f'<a href="{_page_url("research")}"{research_current}>Research</a>'
                        f'<a href="{_page_url("about")}"{about_current}>About</a></nav>'
                    )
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
    st.html("""<footer class="imprint-foot"><span>IMPRINT. Tattoo preview system</span>
      <span class="foot-rule" aria-hidden="true"></span><span class="foot-star" aria-hidden="true">✳</span>
      <span class="foot-rule" aria-hidden="true"></span><span class="foot-methods">[ Warp / Blend / CycleGAN ]</span></footer>""")
