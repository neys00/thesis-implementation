import base64
from pathlib import Path
import streamlit as st

WORDMARK = base64.b64encode((Path(__file__).resolve().parents[1] / "static/wordmark.svg").read_bytes()).decode()


def switch_theme():
    st.session_state.dark_mode = not st.session_state.dark_mode
    st.query_params["theme"] = "dark" if st.session_state.dark_mode else "light"


def heading():
    with st.container(key="topbar"):
        st.html(
            '<a class="brand-mark" href="#studio" aria-label="IMPRINT studio"><img src="/app/static/imprint-mark.png" alt="IMPRINT"></a>'
        )
        st.html(
            '<nav class="top-links" aria-label="Main navigation"><a href="#studio" aria-label="Studio">Studio</a><a href="#research" aria-label="Research">Research</a><a href="#about" aria-label="About">About</a></nav>'
        )
        with st.container(key="nav_actions", horizontal=True):
            with st.container(key="mobile_menu"):
                with st.popover("Menu"):
                    st.html('<nav aria-label="Studio sections"><a href="#studio">Studio</a> · <a href="#research">Research</a> · <a href="#about">About</a></nav>')
            action = "Switch to light mode" if st.session_state.dark_mode else "Switch to dark mode"
            st.button(action, key="theme_button", help=action, on_click=switch_theme)
            with st.popover("Help"):
                if st.button("Replay introduction"):
                    st.session_state.opened = False
                    st.session_state.replay_intro = True
                    st.rerun()
                st.markdown("**How IMPRINT works**")
                st.markdown(
                    "1. **Upload a body photo and tattoo design.** Use a still PNG, JPEG or WebP.\n2. **Confirm the body part.** Choose Arm, Leg or Back in the photo card.\n3. **Adjust the tattoo.** Drag to move, pull a corner to resize, or use Adjust under the canvas. Choose **Confirm placement**, then **Generate preview**.\n4. **Compare results.** Switch between side-by-side and slider views.\n5. **Download.** Download the chosen full-size photograph."
                )
    theme = "dark" if st.session_state.dark_mode else "light"
    st.html(f"""<header id="studio" class="masthead theme-{theme}">
      <h1><img src="data:image/svg+xml;base64,{WORDMARK}" alt="IMPRINT."></h1>
      <div class="mast-title"><strong>TATTOO <br>PREVIEW SYSTEM</strong>
      <p>Visualize, refine and compare tattoo results on your own skin.</p></div></header>""")


def footer():
    st.html("""<footer class="imprint-foot"><span>IMPRINT. Tattoo preview system</span>
      <span class="foot-rule" aria-hidden="true"></span><span class="foot-star" aria-hidden="true">✳</span>
      <span class="foot-rule" aria-hidden="true"></span><a href="#research">[ Warp / Blend / CycleGAN ]</a></footer>""")
