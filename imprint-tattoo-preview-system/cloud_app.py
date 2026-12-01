"""Streamlit Community Cloud entry point. Provision the pinned weights once per worker."""
import runpy
from pathlib import Path

import streamlit as st

from scripts.download_weights import LINKS, download


@st.cache_resource(show_spinner="Preparing verified model weights…")
def prepare_models():
    for name, url in LINKS.items():
        download(name, url)
    return True


try:
    prepare_models()
except (OSError, ValueError) as exc:
    st.error(f"Model setup failed: {exc}")
    if st.button("Retry model setup"):
        st.rerun()
    st.stop()

runpy.run_path(str(Path(__file__).with_name("app.py")), run_name="__main__")
