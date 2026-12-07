"""Headless Streamlit AppTest checks for local & Streamlit Community Cloud entrypoints."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = APP_DIR.parent


def test_reviewer_dashboard_loads_cleanly():
    at = AppTest.from_file(str(APP_DIR / "reviewer_dashboard.py"), default_timeout=15).run()
    assert not at.exception
    assert len(at.metric) == 6
    assert len(at.tabs) == 6
    assert len(at.dataframe) >= 2


def test_root_streamlit_cloud_entrypoint_loads_cleanly():
    at = AppTest.from_file(str(REPO_ROOT / "streamlit_app.py"), default_timeout=15).run()
    assert not at.exception
    assert len(at.metric) == 6
    assert len(at.tabs) == 6
