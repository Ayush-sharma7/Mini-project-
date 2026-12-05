"""Submit complaint page for CivicPulse."""

import pandas as pd
import streamlit as st

from utils.api_client import status_badge, submit_complaint, urgency_badge
from src.location_extractor import format_location
from streamlit_gps_location import gps_location_button


MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB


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


# -----------------------------------------
# IMAGE UPLOAD SECTION
# -----------------------------------------

st.markdown("### 📸 Attach Problem Evidence")

st.caption(
    "Upload a photograph showing the actual civic issue. "
    "This will help officers visually understand the complaint."
)

uploaded_image = st.file_uploader(
    "Choose a complaint image",
    type=["jpg", "jpeg", "png", "webp"],
    accept_multiple_files=False,
    key="complaint_image_upload",
    help="Supported formats: JPG, JPEG, PNG and WEBP. Maximum size: 5 MB."
)

image_bytes = None
image_valid = True

if uploaded_image is not None:

    if uploaded_image.size > MAX_IMAGE_SIZE:
        st.error(
            "Image size exceeds 5 MB. Please upload a smaller image."
        )
        image_valid = False

    else:
        image_bytes = uploaded_image.getvalue()

        st.success("Image uploaded successfully!")

        with st.container(border=True):
            st.markdown("**Image Preview**")

            st.image(
                image_bytes,
                caption=uploaded_image.name,
                use_container_width=True,
            )

            st.caption(
                f"File: {uploaded_image.name} | "
                f"Size: {uploaded_image.size / 1024:.2f} KB"
            )


st.divider()

# -----------------------------------------
# LIVE GPS LOCATION
# -----------------------------------------

st.markdown("### 📍 Share Your Current Location")

st.caption("Allow location access to help officers identify the complaint site.")

location_data = gps_location_button(
    buttonText="📍 Get My Current Location"
)

st.write("GPS Response:", location_data)

if (
    isinstance(location_data, dict)
    and location_data.get("latitude") is not None
    and location_data.get("longitude") is not None
):
    st.session_state["complaint_location"] = {
        "latitude": location_data["latitude"],
        "longitude": location_data["longitude"],
        "accuracy": location_data.get("accuracy"),
    }

gps = st.session_state.get("complaint_location")

if gps:
    st.success("Location detected successfully!")

    col1, col2 = st.columns(2)

    col1.metric("Latitude", f"{gps['latitude']:.6f}")
    col2.metric("Longitude", f"{gps['longitude']:.6f}")

    if gps.get("accuracy") is not None:
        st.caption(f"GPS accuracy: ±{gps['accuracy']:.1f} metres")

    st.link_button(
        "Open Location in Google Maps",
        f"https://www.google.com/maps?q={gps['latitude']},{gps['longitude']}"
    )
else:
    st.info("Share your location using the location button above.")


# -----------------------------------------
# COMPLAINT SUBMISSION FORM
# -----------------------------------------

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


# -----------------------------------------
# SUBMIT COMPLAINT
# -----------------------------------------

if submit_button:

    cleaned = citizen_complaint.strip()

    st.session_state["last_submitted_prediction"] = None
    st.session_state["last_submitted_image"] = None
    st.session_state["last_submitted_image_name"] = None

    if len(cleaned) < 5:

        st.warning(
            "Please enter a complaint with at least 5 characters.",
            title="Complaint too short",
        )

    elif not image_valid:

        st.warning(
            "Please upload a valid image smaller than 5 MB."
        )

    else:

        try:
            with st.spinner("Analyzing complaint with CivicPulse AI..."):

                gps = st.session_state.get("complaint_location") or {}

                result = submit_complaint(
                    cleaned,
                    gps_latitude=gps.get("latitude"),
                    gps_longitude=gps.get("longitude"),
                    gps_accuracy_m=gps.get("accuracy"),
                )

            st.session_state["last_submitted_prediction"] = result

            # Keep image in the current Streamlit session
            if image_bytes is not None:

                st.session_state["last_submitted_image"] = image_bytes
                st.session_state["last_submitted_image_name"] = uploaded_image.name

            st.rerun()

        except Exception as exc:

            st.error(
                f"Complaint submission failed: {exc}",
                title="Submission error",
            )


# -----------------------------------------
# DISPLAY SUBMISSION RESULT
# -----------------------------------------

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

        # ---------------------------------
        # DISPLAY UPLOADED IMAGE
        # ---------------------------------

        submitted_image = st.session_state.get("last_submitted_image")

        if submitted_image:

            st.markdown("### 📸 Complaint Evidence")

            st.image(
                submitted_image,
                caption=st.session_state.get(
                    "last_submitted_image_name",
                    "Uploaded complaint image",
                ),
                use_container_width=True,
            )

            st.info(
                "Image preview is available in the current session. "
                "Permanent image storage and ticket association "
                "have not been integrated yet."
            )

        # ---------------------------------
        # SAFETY ALERTS
        # ---------------------------------

        if result.get("possible_safety_hazard"):

            phrases = ", ".join(
                result.get("matched_safety_phrases") or []
            )

            st.error(
                f"Matched safety indicators: {phrases}. Urgency was escalated to CRITICAL.",
                title="Safety hazard detected",
            )

        # ---------------------------------
        # PREDICTION METRICS
        # ---------------------------------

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

        # ---------------------------------
        # HUMAN REVIEW
        # ---------------------------------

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

        # ---------------------------------
        # ALTERNATIVE PREDICTIONS
        # ---------------------------------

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
                            "label": st.column_config.TextColumn(
                                "Department"
                            ),
                            "score": st.column_config.ProgressColumn(
                                "Confidence",
                                min_value=0.0,
                                max_value=1.0,
                                format="percent",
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
                            "label": st.column_config.TextColumn(
                                "Urgency"
                            ),
                            "score": st.column_config.ProgressColumn(
                                "Confidence",
                                min_value=0.0,
                                max_value=1.0,
                                format="percent",
                            ),
                        },
                        hide_index=True,
                        alt="Top three urgency levels with model confidence",
                    )