"""All complaints search and filtering page for CivicPulse."""

import pandas as pd
import streamlit as st

from utils.api_client import (
    complaints_to_dataframe,
    fetch_complaints,
    show_complaint_drawer,
)

try:
    complaints = fetch_complaints()
except Exception as exc:
    st.error(
        f"Cannot load complaints from CivicPulse backend: {exc}",
        title="Connection error",
    )
    st.stop()

df = complaints_to_dataframe(complaints)

if df.empty:
    st.info("No complaints have been submitted yet.")
    st.stop()


def reset_all_filters() -> None:
    st.session_state["all_search_query"] = ""
    st.session_state["all_dept_filter"] = "All"
    st.session_state["all_urgency_filter"] = []
    st.session_state["all_status_filter"] = "All"


with st.container(horizontal=True, vertical_alignment="bottom"):
    search_query = st.text_input(
        "Search complaints",
        type="search",
        placeholder="Search ticket ID, text, department, or location...",
        key="all_search_query",
    )
    selected_department = st.selectbox(
        "Department",
        ["All"] + sorted(df["department"].dropna().unique().tolist()),
        key="all_dept_filter",
    )
    selected_status = st.selectbox(
        "Status",
        ["All"] + sorted(df["status"].dropna().unique().tolist()),
        key="all_status_filter",
    )
    st.button(
        "Reset",
        icon=":material/restart_alt:",
        type="tertiary",
        on_click=reset_all_filters,
        key="all_reset_btn",
    )

selected_urgencies = st.pills(
    "Filter by urgency",
    ["critical", "high", "medium", "low"],
    selection_mode="multi",
    key="all_urgency_filter",
)

filtered_df = df.copy()

if search_query.strip():
    query = search_query.strip().lower()
    mask = (
        filtered_df["id"].astype(str).str.lower().str.contains(query, regex=False)
        | filtered_df["complaint"].astype(str).str.lower().str.contains(query, regex=False)
        | filtered_df["department"].astype(str).str.lower().str.contains(query, regex=False)
        | filtered_df["location_display"].astype(str).str.lower().str.contains(query, regex=False)
    )
    filtered_df = filtered_df[mask]

if selected_department != "All":
    filtered_df = filtered_df[filtered_df["department"] == selected_department]

if selected_urgencies:
    filtered_df = filtered_df[filtered_df["urgency"].str.lower().isin(selected_urgencies)]

if selected_status != "All":
    filtered_df = filtered_df[filtered_df["status"] == selected_status]

filtered_df = filtered_df.reset_index(drop=True)

st.caption(f"Showing {len(filtered_df)} of {len(df)} complaints")

table_df = pd.DataFrame(
    {
        "action": [":material/visibility: Inspect"] * len(filtered_df),
        "id": filtered_df["id"],
        "complaint": filtered_df["complaint"],
        "department": filtered_df["department"],
        "urgency": filtered_df["urgency"].str.upper(),
        "dept_conf": filtered_df["department_confidence"],
        "location": filtered_df["location_display"],
        "safety_hazard": filtered_df["possible_safety_hazard"],
        "status": filtered_df["status"],
        "review_required": filtered_df["review_required"],
    }
)

st.dataframe(
    table_df,
    column_config={
        "action": st.column_config.ButtonColumn(
            "Details",
            key="all_complaints_action",
            type="tertiary",
            alignment="center",
        ),
        "id": st.column_config.NumberColumn("Ticket #", format="%d"),
        "complaint": st.column_config.TextColumn("Complaint", width="large"),
        "department": st.column_config.TextColumn("Department"),
        "urgency": st.column_config.TextColumn("Urgency"),
        "dept_conf": st.column_config.ProgressColumn(
            "AI conf.", min_value=0.0, max_value=1.0, format="percent"
        ),
        "location": st.column_config.TextColumn("Location"),
        "safety_hazard": st.column_config.CheckboxColumn("Safety hazard"),
        "status": st.column_config.TextColumn("Status"),
        "review_required": st.column_config.CheckboxColumn("Needs review"),
    },
    hide_index=True,
    key="all_complaints_table",
    alt="Filtered list of registered civic complaints with AI classification confidence and review status",
)

clicked = st.session_state.get("all_complaints_action")
if clicked is not None:
    row_idx = int(clicked["row"])
    if 0 <= row_idx < len(filtered_df):
        show_complaint_drawer(filtered_df.iloc[row_idx].to_dict())
