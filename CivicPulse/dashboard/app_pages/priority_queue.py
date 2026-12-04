"""Priority queue page for CivicPulse."""

import streamlit as st

from utils.api_client import (
    complaints_to_dataframe,
    fetch_complaints,
    review_complaint,
    status_badge,
    urgency_badge,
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
    st.info("No complaints available in the queue.")
    st.stop()

priority_df = df[
    (df["urgency"].isin(["high", "critical"]))
    | df["possible_safety_hazard"]
    | df["review_required"]
].copy()

if priority_df.empty:
    st.success(
        "All high-priority and review-flagged complaints have been handled.",
        title="Priority queue clear",
    )
    st.stop()

urgency_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
priority_df["priority_rank"] = priority_df["urgency"].str.lower().map(urgency_order).fillna(4)
priority_df = priority_df.sort_values(
    by=["possible_safety_hazard", "priority_rank", "review_required", "id"],
    ascending=[False, True, False, False],
)

filter_mode = st.segmented_control(
    "Queue filter",
    ["All priority", "Safety hazards", "Critical & high", "Needs review"],
    default="All priority",
    required=True,
    key="priority_filter_mode",
)

if filter_mode == "Safety hazards":
    priority_df = priority_df[priority_df["possible_safety_hazard"]]
elif filter_mode == "Critical & high":
    priority_df = priority_df[priority_df["urgency"].isin(["critical", "high"])]
elif filter_mode == "Needs review":
    priority_df = priority_df[priority_df["review_required"]]

summary_cols = st.columns(3)
summary_cols[0].metric("Queue items", len(priority_df), border=True, height="stretch")
summary_cols[1].metric(
    "Safety hazards",
    int(priority_df["possible_safety_hazard"].sum()) if not priority_df.empty else 0,
    border=True,
    height="stretch",
)
summary_cols[2].metric(
    "Awaiting review",
    int(priority_df["review_required"].sum()) if not priority_df.empty else 0,
    border=True,
    height="stretch",
)

if priority_df.empty:
    st.info(f"No complaints match the '{filter_mode}' filter.")
    st.stop()

st.space("small")

for _, row in priority_df.iterrows():
    cid = int(row["id"])
    hazard_tag = " | SAFETY HAZARD" if row["possible_safety_hazard"] else ""
    expander_label = (
        f"Ticket #{cid} | {str(row['urgency']).upper()}{hazard_tag} | {row['department']}"
    )

    with st.expander(expander_label, expanded=bool(row["possible_safety_hazard"])):
        st.markdown(f"{urgency_badge(row['urgency'])}  {status_badge(row['status'])}")
        st.write(row["complaint"])

        info_cols = st.columns(3)
        info_cols[0].caption(f"Location: {row['location_display']}")
        info_cols[1].caption(f"Dept confidence: {row['department_confidence']:.1%}")
        info_cols[2].caption(f"Urgency confidence: {row['urgency_confidence']:.1%}")

        if row["possible_safety_hazard"]:
            phrases = ", ".join(row.get("matched_safety_phrases") or [])
            st.error(
                f"Matched indicators: {phrases or 'Safety phrase detected'}",
                title="Safety hazard detected",
            )

        reasons = row.get("review_reasons") or []
        if reasons:
            st.warning(
                "\n".join(f"- {reason}" for reason in reasons),
                title="AI review flags",
            )

        if row["review_required"]:
            with st.container(horizontal=True):
                if st.button(
                    "Approve & mark In Progress",
                    icon=":material/check_circle:",
                    key=f"pq_approve_{cid}",
                    type="primary",
                ):
                    try:
                        review_complaint(
                            complaint_id=cid,
                            department=row["department"],
                            urgency=row["urgency"],
                            status="In Progress",
                            reviewer_notes="Approved from priority queue.",
                            review_required=False,
                        )
                        st.success(f"Ticket #{cid} approved and moved to In Progress.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not update ticket #{cid}: {exc}")
