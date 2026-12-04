"""Submit complaint page for CivicPulse."""

import pandas as pd
import streamlit as st

from utils.api_client import status_badge, submit_complaint, urgency_badge
from src.location_extractor import format_location

EXAMPLE_COMPLAINTS = {
    "Safety hazard (electricity)": (
        "There is a live electric wire sparking near Sector 14 Metro Station and it is dangerous for pedestrians."
    ),
    "Water supply leakage": (
        "Major water pipeline leakage in Krishna Nagar near Central Hospital since morning."
    ),
    "Road pothole repair": (
        "Deep potholes on MG Road outside City Market are causing traffic jams and two-wheeler accidents."
    ),
    "Sanitation overflow": (
        "Garbage has not been collected for five days in Block B near Green Park."
    ),
}

st.subheader("Register a new complaint")

selected_example = st.pills(
    "Quick sample complaints",
    list(EXAMPLE_COMPLAINTS.keys()),
    key="submit_example_pill",
)

if selected_example and st.session_state.get("last_applied_example") != selected_example:
    st.session_state["complaint_input_text"] = EXAMPLE_COMPLAINTS[selected_example]
    st.session_state["last_applied_example"] = selected_example

with st.form("citizen_complaint_form"):
    citizen_complaint = st.text_area(
        "Describe your problem",
        key="complaint_input_text",
        placeholder="Example: There is a water leakage problem in Krishna Nagar near Central Hospital.",
        height=140,
        max_chars=2000,
    )

    submit_button = st.form_submit_button(
        "Submit complaint",
        icon=":material/send:",
        type="primary",
        width="content",
    )

if submit_button:
    cleaned = citizen_complaint.strip()
    if len(cleaned) < 5:
        st.warning(
            "Please enter a complaint with at least 5 characters.",
            title="Complaint too short",
        )
    else:
        try:
            with st.spinner("Analyzing complaint with CivicPulse AI..."):
                result = submit_complaint(cleaned)
            st.session_state["last_submitted_prediction"] = result
        except Exception as exc:
            st.error(f"Complaint submission failed: {exc}", title="Submission error")

result = st.session_state.get("last_submitted_prediction")
if result:
    st.success(
        f"Ticket #{result['complaint_id']} registered and routed for human verification.",
        title="Complaint submitted",
    )

    with st.container(border=True):
        st.subheader("AI triage & routing result")
        st.markdown(
            f"{urgency_badge(result['urgency'])}  {status_badge(result['status'])}"
        )

        if result.get("possible_safety_hazard"):
            phrases = ", ".join(result.get("matched_safety_phrases") or [])
            st.error(
                f"Matched safety indicators: {phrases}. Urgency was escalated to CRITICAL.",
                title="Safety hazard detected",
            )

        res_cols = st.columns(3)
        res_cols[0].metric(
            "Predicted department",
            result["department"],
            delta=f"{result['department_confidence']:.1%} confidence",
            delta_color="off",
            border=True,
            height="stretch",
        )
        res_cols[1].metric(
            "Assigned urgency",
            str(result["urgency"]).upper(),
            delta=f"{result['urgency_confidence']:.1%} model confidence",
            delta_color="off",
            border=True,
            height="stretch",
        )
        res_cols[2].metric(
            "Extracted location",
            format_location(result.get("location")),
            delta=result.get("location_type", ""),
            delta_color="off",
            border=True,
            height="stretch",
        )

        reasons = result.get("review_reasons") or []
        if reasons:
            st.warning(
                "\n".join(f"- {reason}" for reason in reasons),
                title="Flagged for human verification",
            )
        else:
            st.info(
                "Prediction confidence met automated thresholds; queued for routine human verification.",
                title="Human verification required",
            )

        dept_alts = result.get("department_alternatives") or []
        urg_alts = result.get("urgency_alternatives") or []
        if dept_alts or urg_alts:
            alt_col1, alt_col2 = st.columns(2)
            with alt_col1:
                if dept_alts:
                    st.markdown("**Top department candidates**")
                    st.dataframe(
                        pd.DataFrame(dept_alts),
                        column_config={
                            "label": st.column_config.TextColumn("Department"),
                            "score": st.column_config.ProgressColumn(
                                "Confidence", min_value=0.0, max_value=1.0, format="percent"
                            ),
                        },
                        hide_index=True,
                        alt="Top three candidate departments with model confidence",
                    )
            with alt_col2:
                if urg_alts:
                    st.markdown("**Top urgency candidates**")
                    st.dataframe(
                        pd.DataFrame(urg_alts),
                        column_config={
                            "label": st.column_config.TextColumn("Urgency"),
                            "score": st.column_config.ProgressColumn(
                                "Confidence", min_value=0.0, max_value=1.0, format="percent"
                            ),
                        },
                        hide_index=True,
                        alt="Top three urgency levels with model confidence",
                    )
