"""Dashboard overview page for CivicPulse."""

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
    cols = st.columns(4)
    cols[0].metric("Total complaints", 0, border=True, height="stretch")
    cols[1].metric("Pending reviews", 0, border=True, height="stretch")
    cols[2].metric("High / critical", 0, border=True, height="stretch")
    cols[3].metric("Resolved", 0, border=True, height="stretch")
    st.info(
        "No complaints have been submitted yet. Open **Submit complaint** to register the first grievance.",
        title="Queue is empty",
    )
    st.stop()

total = len(df)
pending = int(df["review_required"].sum())
high_priority = int(df["urgency"].isin(["high", "critical"]).sum())
safety_hazards = int(df["possible_safety_hazard"].sum())
resolved = int((df["status"] == "Resolved").sum())

kpi_cols = st.columns(4)
kpi_cols[0].metric("Total complaints", total, border=True, height="stretch")
kpi_cols[1].metric(
    "Pending reviews",
    pending,
    help="Complaints awaiting human verification.",
    border=True,
    height="stretch",
)
kpi_cols[2].metric(
    "High / critical",
    high_priority,
    delta=f"{safety_hazards} safety hazard(s)" if safety_hazards else None,
    delta_color="inverse" if safety_hazards else "off",
    border=True,
    height="stretch",
)
kpi_cols[3].metric("Resolved", resolved, border=True, height="stretch")

st.space("small")

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    with st.container(border=True):
        st.subheader("Complaints by department")
        dept_counts = (
            df["department"]
            .value_counts()
            .rename_axis("Department")
            .reset_index(name="Complaints")
            .sort_values("Complaints", ascending=True)
        )
        top_dept = dept_counts.iloc[-1]
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": "3%", "right": "6%", "top": "8%", "bottom": "8%", "containLabel": True},
                "dataset": {"source": dept_counts},
                "xAxis": {"type": "value", "minInterval": 1},
                "yAxis": {"type": "category"},
                "series": [
                    {
                        "type": "bar",
                        "name": "Complaints",
                        "encode": {"x": "Complaints", "y": "Department"},
                    }
                ],
            },
            height=max(240, 60 + 36 * len(dept_counts)),
            alt=f"Complaint counts by department, highest for {top_dept['Department']} ({top_dept['Complaints']})",
        )

with chart_col2:
    with st.container(border=True):
        st.subheader("Complaints by urgency")
        urgency_order = ["critical", "high", "medium", "low"]
        urg_counts = (
            df["urgency"]
            .str.lower()
            .value_counts()
            .reindex(urgency_order, fill_value=0)
            .rename_axis("Urgency")
            .reset_index(name="Complaints")
        )
        urg_counts["Urgency"] = urg_counts["Urgency"].str.title()
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": "4%", "right": "4%", "top": "8%", "bottom": "10%", "containLabel": True},
                "dataset": {"source": urg_counts},
                "xAxis": {"type": "category"},
                "yAxis": {"type": "value", "minInterval": 1},
                "series": [
                    {
                        "type": "bar",
                        "name": "Complaints",
                        "encode": {"x": "Urgency", "y": "Complaints"},
                    }
                ],
            },
            height=240,
            alt="Complaint volume across Critical, High, Medium, and Low urgency levels",
        )

st.space("small")

with st.container(border=True):
    st.subheader("Recent complaints")
    recent_df = df.sort_values(by="id", ascending=False).head(8).reset_index(drop=True)
    table_df = pd.DataFrame(
        {
            "action": [":material/visibility: View"] * len(recent_df),
            "id": recent_df["id"],
            "complaint": recent_df["complaint"],
            "department": recent_df["department"],
            "urgency": recent_df["urgency"].str.upper(),
            "location": recent_df["location_display"],
            "status": recent_df["status"],
            "review_required": recent_df["review_required"],
        }
    )

    st.dataframe(
        table_df,
        column_config={
            "action": st.column_config.ButtonColumn(
                "Details",
                key="dashboard_recent_action",
                type="tertiary",
                alignment="center",
            ),
            "id": st.column_config.NumberColumn("Ticket #", format="%d"),
            "complaint": st.column_config.TextColumn("Complaint", width="large"),
            "department": st.column_config.TextColumn("Department"),
            "urgency": st.column_config.TextColumn("Urgency"),
            "location": st.column_config.TextColumn("Location"),
            "status": st.column_config.TextColumn("Status"),
            "review_required": st.column_config.CheckboxColumn("Needs review"),
        },
        hide_index=True,
        key="dashboard_recent_table",
        alt="Eight most recently registered public complaints",
    )

    clicked = st.session_state.get("dashboard_recent_action")
    if clicked is not None:
        row_idx = int(clicked["row"])
        if 0 <= row_idx < len(recent_df):
            show_complaint_drawer(recent_df.iloc[row_idx].to_dict())
