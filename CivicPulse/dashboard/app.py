"""CivicPulse multipage Streamlit application entrypoint (dashboard/ directory)."""

from pathlib import Path
import sys

DASHBOARD_DIR = Path(__file__).resolve().parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from utils.navigation import run_civicpulse_ui

run_civicpulse_ui("app_pages")
