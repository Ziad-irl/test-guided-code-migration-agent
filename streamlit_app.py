"""Root entrypoint for Streamlit Community Cloud deployment.

Delegates directly to code-migration-agent/reviewer_dashboard.py so the repository
deploys out of the box whether Streamlit Cloud targets `streamlit_app.py` (default)
or `code-migration-agent/reviewer_dashboard.py`.
"""

from pathlib import Path
import runpy
import sys

APP_DIR = Path(__file__).resolve().parent / "code-migration-agent"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

runpy.run_path(str(APP_DIR / "reviewer_dashboard.py"), run_name="__main__")
