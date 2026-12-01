from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_studio_starts_empty_without_submitting_inference():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45
    )
    app.session_state["opened"] = True
    app.run()
    assert not app.exception, app.exception
    assert app.session_state["step"] == "upload"
    assert app.session_state["body"] is None and app.session_state["part"] is None
    assert "job" not in app.session_state
    assert len(app.get("file_uploader")) == 1


def test_about_route_renders_without_starting_inference():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45
    )
    app.query_params["page"] = "about"
    app.session_state["opened"] = True
    app.run()
    assert not app.exception, app.exception
    assert "job" not in app.session_state


def test_research_route_renders_without_starting_inference():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45
    )
    app.query_params["page"] = "research"
    app.session_state["opened"] = True
    app.run()
    assert not app.exception, app.exception
    assert "job" not in app.session_state
