"""Reports and analytics page for CivicPulse."""

import streamlit as st

from utils.api_client import complaints_to_dataframe, fetch_complaints

try:
    complaints = fetch_complaints()
except Exception as exc:
    st.error(
        f"Cannot load analytics data from CivicPulse backend: {exc}",
        title="Connection error",
    )
    st.stop()

df = complaints_to_dataframe(complaints)

if df.empty:
    st.info("No data available for generating reports.")
    st.stop()

total = len(df)
pending = int(df["review_required"].sum())
resolved = int((df["status"] == "Resolved").sum())
avg_dept_conf = float(df["department_confidence"].mean())

kpi_cols = st.columns(4)
kpi_cols[0].metric("Total complaints", total, border=True, height="stretch")
kpi_cols[1].metric("Pending reviews", pending, border=True, height="stretch")
kpi_cols[2].metric("Resolved complaints", resolved, border=True, height="stretch")
kpi_cols[3].metric(
    "Avg department confidence",
    f"{avg_dept_conf:.1%}",
    border=True,
    height="stretch",
)

st.space("small")

col1, col2 = st.columns(2)

with col1:
    with st.container(border=True):
        st.subheader("Department workload")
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
            alt=f"Department workload breakdown, led by {top_dept['Department']} with {top_dept['Complaints']} tickets",
        )

with col2:
    with st.container(border=True):
        st.subheader("Urgency distribution")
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
                "tooltip": {"trigger": "item"},
                "dataset": {"source": urg_counts},
                "series": [
                    {
                        "type": "pie",
                        "radius": ["42%", "72%"],
                        "label": {"formatter": "{b}: {c} ({d}%)"},
                        "encode": {"itemName": "Urgency", "value": "Complaints"},
                    }
                ],
            },
            height=260,
            alt="Share of complaints by urgency level across Critical, High, Medium, and Low",
        )

st.space("small")

with st.container(border=True):
    st.subheader("Workflow status pipeline")
    status_counts = (
        df["status"]
        .value_counts()
        .rename_axis("Status")
        .reset_index(name="Complaints")
    )
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "grid": {"left": "4%", "right": "4%", "top": "8%", "bottom": "10%", "containLabel": True},
            "dataset": {"source": status_counts},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "minInterval": 1},
            "series": [
                {
                    "type": "bar",
                    "name": "Complaints",
                    "encode": {"x": "Status", "y": "Complaints"},
                }
            ],
        },
        height=240,
        alt="Complaint count across workflow statuses from Pending human review to Resolved",
    )

st.space("small")

export_df = df.drop(columns=["location_display"], errors="ignore").copy()
csv_data = export_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download complaint report (CSV)",
    data=csv_data,
    file_name="civicpulse_complaints_report.csv",
    mime="text/csv",
    icon=":material/download:",
    type="primary",
    width="content",
)
