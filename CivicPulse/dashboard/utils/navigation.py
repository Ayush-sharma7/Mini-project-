"""Shared multipage navigation builder for CivicPulse Streamlit entrypoints."""

from pathlib import Path
import sys

import streamlit as st

DASHBOARD_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = DASHBOARD_DIR.parent

if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from utils.api_client import clear_complaint_caches


def run_civicpulse_ui(pages_prefix: str = "app_pages") -> None:
    """Configure page chrome, register multipage navigation, and run the active page."""
    st.set_page_config(
        page_icon=":material/account_balance:",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    pages = [
        st.Page(
            f"{pages_prefix}/dashboard.py",
            title="Dashboard",
            icon=":material/dashboard:",
            help="Overview of public grievances, KPI metrics, department charts, and recent tickets.",
            default=True,
        ),
        st.Page(
            f"{pages_prefix}/submit_complaint.py",
            title="Submit complaint",
            icon=":material/add_comment:",
            help="Submit a new public grievance and inspect AI routing, urgency, location, and safety triage.",
        ),
        st.Page(
            f"{pages_prefix}/priority_queue.py",
            title="Priority queue",
            icon=":material/priority_high:",
            help="Triage safety hazards, critical/high urgency grievances, and low-confidence predictions.",
        ),
        st.Page(
            f"{pages_prefix}/all_complaints.py",
            title="All complaints",
            icon=":material/list_alt:",
            help="Search, filter, and inspect every registered grievance in a sortable table.",
        ),
        st.Page(
            f"{pages_prefix}/human_review.py",
            title="Human review",
            icon=":material/fact_check:",
            help="Verify AI department and urgency predictions, add reviewer notes, and update ticket status.",
        ),
        st.Page(
            f"{pages_prefix}/reports.py",
            title="Reports & analytics",
            icon=":material/analytics:",
            help="Analyze department workload, urgency mix, resolution pipeline, and export CSV reports.",
        ),
    ]

    current_page = st.navigation(pages, position="sidebar")

    with st.sidebar:
        st.divider()
        if st.button(
            "Refresh data",
            icon=":material/refresh:",
            width="stretch",
            key="sidebar_refresh",
        ):
            clear_complaint_caches()
            st.rerun()
        st.caption("AI-powered civic administration")
        st.caption("CivicPulse v2.0")

    with st.container(horizontal=True, vertical_alignment="center"):
        with st.container(gap=None):
            st.title(current_page.title, icon=current_page.icon, anchor=False)
            if current_page.help:
                st.caption(current_page.help)

    st.divider()

    current_page.run()

    st.divider()
    st.caption("CivicPulse | AI recommendations require human verification.")
