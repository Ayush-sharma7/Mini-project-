"""Streamlit Community Cloud entrypoint for CivicPulse."""

from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent
DASHBOARD_DIR = BASE_DIR / "dashboard"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from utils.navigation import run_civicpulse_ui

run_civicpulse_ui("dashboard/app_pages")
