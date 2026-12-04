"""Human review and workflow status update page for CivicPulse."""

import pandas as pd
import streamlit as st

from utils.api_client import (
    complaints_to_dataframe,
    fetch_complaints,
    fetch_metadata,
    review_complaint,
    status_badge,
    urgency_badge,
)

try:
    complaints = fetch_complaints()
    metadata = fetch_metadata()
except Exception as exc:
    st.error(
        f"Cannot load review queue from CivicPulse backend: {exc}",
        title="Connection error",
    )
    st.stop()

df = complaints_to_dataframe(complaints)

if df.empty:
    st.info("No complaints available for review.")
    st.stop()

queue_scope = st.segmented_control(
    "Complaint scope",
    ["Pending review", "All complaints"],
    default="Pending review",
    required=True,
    key="review_scope_control",
)

review_df = df[df["review_required"]] if queue_scope == "Pending review" else df

if review_df.empty:
    st.success(
        "No complaints currently await human review. Switch to **All complaints** to update status on existing tickets.",
        title="All caught up",
    )
    st.stop()

review_df = review_df.sort_values(by="id", ascending=False).reset_index(drop=True)

ticket_options = review_df["id"].astype(int).tolist()
label_map = {
    int(row["id"]): (
        f"#{int(row['id'])} | {str(row['urgency']).upper()} | "
        f"{row['department']} — {str(row['complaint'])[:65]}"
    )
    for _, row in review_df.iterrows()
}

selected_id = st.selectbox(
    "Select complaint to review",
    ticket_options,
    format_func=lambda cid: label_map[cid],
    key="human_review_selected_id",
)

selected = review_df[review_df["id"] == selected_id].iloc[0]

left_col, right_col = st.columns([1.2, 1.0])

with left_col:
    with st.container(border=True):
        st.subheader(f"Ticket #{selected_id}")
        st.markdown(
            f"{urgency_badge(selected['urgency'])}  {status_badge(selected['status'])}"
        )
        st.info(selected["complaint"])

        if selected["possible_safety_hazard"]:
            phrases = ", ".join(selected.get("matched_safety_phrases") or [])
            st.error(
                f"Matched phrases: {phrases or 'Safety hazard indicator'}. Review carefully before approval.",
                title="Safety hazard flagged",
            )

        reasons = selected.get("review_reasons") or []
        if reasons:
            st.warning(
                "\n".join(f"- {reason}" for reason in reasons),
                title="AI review flags",
            )

        st.table(
            {
                ":material/apartment: AI department": selected["department"],
                ":material/analytics: Dept confidence": f"{selected['department_confidence']:.1%}",
                ":material/speed: AI urgency": str(selected["urgency"]).upper(),
                ":material/analytics: Urgency confidence": f"{selected['urgency_confidence']:.1%}",
                ":material/location_on: Extracted location": selected["location_display"],
                ":material/schedule: Created at": str(selected.get("created_at") or "—"),
            },
            border="horizontal",
            width="content",
        )

        dept_alts = selected.get("department_alternatives") or []
        if dept_alts:
            st.markdown("**Candidate departments**")
            st.dataframe(
                pd.DataFrame(dept_alts),
                column_config={
                    "label": st.column_config.TextColumn("Department"),
                    "score": st.column_config.ProgressColumn(
                        "Confidence", min_value=0.0, max_value=1.0, format="percent"
                    ),
                },
                hide_index=True,
                alt="Top candidate departments predicted by the classifier",
            )

with right_col:
    departments = metadata["departments"]
    urgency_options = metadata["urgencies"]
    status_options = [s for s in metadata["statuses"] if s != "Pending human review"]

    dept_idx = (
        departments.index(selected["department"])
        if selected["department"] in departments
        else 0
    )
    urg_idx = (
        urgency_options.index(str(selected["urgency"]).lower())
        if str(selected["urgency"]).lower() in urgency_options
        else 1
    )
    status_idx = (
        status_options.index(selected["status"])
        if selected["status"] in status_options
        else 0
    )

    with st.form(f"review_form_{selected_id}"):
        st.subheader("Verification decision")

        reviewed_department = st.selectbox(
            "Assigned department",
            departments,
            index=dept_idx,
        )
        reviewed_urgency = st.selectbox(
            "Confirmed urgency",
            urgency_options,
            index=urg_idx,
            format_func=lambda u: u.upper(),
        )
        reviewed_status = st.selectbox(
            "Workflow status",
            status_options,
            index=status_idx,
        )
        reviewer_notes = st.text_area(
            "Reviewer notes (optional)",
            value=str(selected.get("reviewer_notes") or ""),
            placeholder="Add verification notes or dispatch instructions...",
            max_chars=1000,
            height=100,
        )
        keep_flagged = st.checkbox(
            "Keep flagged for follow-up review",
            value=False,
        )

        submitted = st.form_submit_button(
            "Submit review decision",
            icon=":material/verified:",
            type="primary",
            width="stretch",
        )

    if submitted:
        try:
            review_complaint(
                complaint_id=int(selected_id),
                department=reviewed_department,
                urgency=reviewed_urgency,
                status=reviewed_status,
                reviewer_notes=reviewer_notes.strip() or None,
                review_required=keep_flagged,
            )
            st.success(f"Ticket #{selected_id} updated to {reviewed_status}.")
            st.rerun()
        except Exception as exc:
            st.error(f"Review update failed: {exc}", title="Update failed")
