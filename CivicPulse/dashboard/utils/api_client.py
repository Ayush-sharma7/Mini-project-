"""Shared data, API client, and formatting helpers for CivicPulse dashboard."""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Any

import pandas as pd
import requests
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.database import get_database_path, initialize_database
from backend.main import (
    ComplaintRequest,
    ReviewRequest,
    delete_complaint as api_delete_complaint,
    get_complaints as api_get_complaints,
    get_metadata as api_get_metadata,
    predict as api_predict,
    review_complaint as api_review_complaint,
)
from src.location_extractor import format_location


def get_api_url() -> str | None:
    """Return external API URL if configured, else None for direct in-process mode."""
    configured = os.environ.get("CIVICPULSE_API_URL", "").strip()
    return configured.rstrip("/") if configured else None


@st.cache_data(ttl=15, show_spinner=False)
def _fetch_complaints_cached(cache_scope: str) -> list[dict[str, Any]]:
    """Fetch all registered complaints from the configured API or local backend."""
    api_url = get_api_url()
    if api_url:
        response = requests.get(f"{api_url}/complaints", timeout=10)
        response.raise_for_status()
        return response.json()["complaints"]

    initialize_database()
    return api_get_complaints()["complaints"]


def fetch_complaints() -> list[dict[str, Any]]:
    """Fetch complaints scoped to the active API URL or database path."""
    scope = get_api_url() or str(get_database_path())
    return _fetch_complaints_cached(scope)


@st.cache_data(ttl=300, show_spinner=False)
def fetch_metadata() -> dict[str, list[str]]:
    """Fetch supported departments, urgencies, and statuses."""
    api_url = get_api_url()
    if api_url:
        response = requests.get(f"{api_url}/metadata", timeout=10)
        response.raise_for_status()
        return response.json()

    initialize_database()
    return api_get_metadata()


def clear_complaint_caches() -> None:
    """Invalidate cached complaint lists after any write operation."""
    _fetch_complaints_cached.clear()


def submit_complaint(
    complaint: str,
    gps_latitude: float | None = None,
    gps_longitude: float | None = None,
    gps_accuracy_m: float | None = None,
) -> dict[str, Any]:
    """Submit a complaint and optional citizen-consented GPS coordinates."""
    payload = {
        "complaint": complaint,
        "gps_latitude": gps_latitude,
        "gps_longitude": gps_longitude,
        "gps_accuracy_m": gps_accuracy_m,
    }

    api_url = get_api_url()
    if api_url:
        response = requests.post(
            f"{api_url}/predict",
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        result = response.json()
    else:
        initialize_database()
        result = api_predict(ComplaintRequest(**payload))

    clear_complaint_caches()
    return result


def review_complaint(
    complaint_id: int,
    department: str,
    urgency: str,
    status: str,
    reviewer_notes: str | None = None,
    review_required: bool = False,
) -> dict[str, Any]:
    """Submit a human review update for a complaint."""
    api_url = get_api_url()
    payload = {
        "department": department,
        "urgency": urgency,
        "status": status,
        "reviewer_notes": reviewer_notes,
        "review_required": review_required,
    }
    if api_url:
        response = requests.put(
            f"{api_url}/complaints/{complaint_id}/review",
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()
    else:
        initialize_database()
        result = api_review_complaint(complaint_id, ReviewRequest(**payload))

    clear_complaint_caches()
    return result


def delete_complaint(complaint_id: int) -> dict[str, Any]:
    """Delete a complaint by ID."""
    api_url = get_api_url()
    if api_url:
        response = requests.delete(
            f"{api_url}/complaints/{complaint_id}",
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()
    else:
        initialize_database()
        result = api_delete_complaint(complaint_id)

    clear_complaint_caches()
    return result


def complaints_to_dataframe(complaints: list[dict[str, Any]]) -> pd.DataFrame:
    """Normalize complaints payload into a display-ready DataFrame."""
    if not complaints:
        return pd.DataFrame()

    df = pd.DataFrame(complaints)
    df["review_required"] = df["review_required"].astype(bool)
    df["possible_safety_hazard"] = df["possible_safety_hazard"].astype(bool)
    df["location_display"] = df["location"].apply(format_location)
    df["department_confidence"] = pd.to_numeric(
        df["department_confidence"], errors="coerce"
    ).fillna(0.0)
    df["urgency_confidence"] = pd.to_numeric(
        df["urgency_confidence"], errors="coerce"
    ).fillna(0.0)
    return df


def urgency_badge(urgency: str) -> str:
    """Return a color-plus-text Markdown badge for an urgency level."""
    level = (urgency or "").lower()
    mapping = {
        "critical": ":red-badge[:material/warning: Critical]",
        "high": ":orange-badge[:material/priority_high: High]",
        "medium": ":blue-badge[:material/schedule: Medium]",
        "low": ":green-badge[:material/check_circle: Low]",
    }
    return mapping.get(level, f":gray-badge[{level.title() or 'Unknown'}]")


def status_badge(status: str) -> str:
    """Return a color-plus-text Markdown badge for complaint workflow status."""
    mapping = {
        "Pending human review": ":orange-badge[:material/pending_actions: Pending human review]",
        "Approved": ":blue-badge[:material/thumb_up: Approved]",
        "In Progress": ":violet-badge[:material/engineering: In Progress]",
        "Resolved": ":green-badge[:material/task_alt: Resolved]",
    }
    return mapping.get(status, f":gray-badge[{status}]")


@st.dialog("Complaint details", width="medium", position="right")
def show_complaint_drawer(record: dict[str, Any]) -> None:
    """Render full complaint diagnostics and quick delete in a side drawer."""
    st.markdown(f"### Ticket #{record['id']}")
    st.markdown(f"{urgency_badge(record['urgency'])}  {status_badge(record['status'])}")

    if record.get("possible_safety_hazard"):
        phrases = ", ".join(record.get("matched_safety_phrases") or [])
        st.error(
            f"Matched safety phrases: {phrases or 'Safety indicator detected'}",
            title="Safety hazard flagged",
        )

    st.markdown("**Complaint text**")
    st.info(record["complaint"])

    meta = {
        ":material/apartment: Department": record["department"],
        ":material/analytics: Dept confidence": f"{record['department_confidence']:.1%}",
        ":material/speed: Urgency": str(record["urgency"]).upper(),
        ":material/analytics: Urgency confidence": f"{record['urgency_confidence']:.1%}",
        ":material/location_on: Text-extracted location": format_location(record.get("location")),
        ":material/fact_check: Review required": "Yes" if record["review_required"] else "No",
        ":material/schedule: Submitted at": str(record.get("created_at") or "—"),
    }
    if record.get("gps_latitude") is not None and record.get("gps_longitude") is not None:
        meta[":material/my_location: GPS latitude"] = f"{record['gps_latitude']:.6f}"
        meta[":material/my_location: GPS longitude"] = f"{record['gps_longitude']:.6f}"
        if record.get("gps_accuracy_m") is not None:
            meta[":material/my_location: GPS accuracy"] = f"±{record['gps_accuracy_m']:.1f} m"

    if record.get("reviewed_at"):
        meta[":material/verified: Reviewed at"] = str(record["reviewed_at"])
    if record.get("reviewer_notes"):
        meta[":material/notes: Reviewer notes"] = str(record["reviewer_notes"])

    st.table(meta, border="horizontal", width="content")

    gps_maps_url = record.get("gps_maps_url")
    if gps_maps_url:
        st.link_button("Open reported GPS location in Google Maps", gps_maps_url)

    reasons = record.get("review_reasons") or []
    if reasons:
        st.markdown("**Review reasons**")
        for reason in reasons:
            st.markdown(f"- {reason}")

    dept_alts = record.get("department_alternatives") or []
    urg_alts = record.get("urgency_alternatives") or []
    if dept_alts or urg_alts:
        col_a, col_b = st.columns(2)
        if dept_alts:
            with col_a:
                st.markdown("**Top department predictions**")
                st.dataframe(
                    pd.DataFrame(dept_alts),
                    column_config={
                        "label": st.column_config.TextColumn("Department"),
                        "score": st.column_config.ProgressColumn(
                            "Confidence", min_value=0.0, max_value=1.0, format="percent"
                        ),
                    },
                    hide_index=True,
                    alt="Top department predictions and confidence scores",
                )
        if urg_alts:
            with col_b:
                st.markdown("**Top urgency predictions**")
                st.dataframe(
                    pd.DataFrame(urg_alts),
                    column_config={
                        "label": st.column_config.TextColumn("Urgency"),
                        "score": st.column_config.ProgressColumn(
                            "Confidence", min_value=0.0, max_value=1.0, format="percent"
                        ),
                    },
                    hide_index=True,
                    alt="Top urgency predictions and confidence scores",
                )

    st.divider()
    if st.button(
        "Delete complaint",
        icon=":material/delete:",
        type="secondary",
        key=f"drawer_delete_{record['id']}",
    ):
        try:
            delete_complaint(int(record["id"]))
            st.success(f"Deleted complaint #{record['id']}.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not delete complaint: {exc}")
