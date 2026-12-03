
import requests
import pandas as pd
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="CivicPulse | Admin Dashboard",
    page_icon="CP",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.stApp {
    background-color: #f4f7fb;
}

[data-testid="stHeader"] {
    background-color: transparent;
}

[data-testid="stSidebar"] {
    background-color: #14243a;
    border-right: 1px solid #263b55;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #ffffff !important;
}

[data-testid="stAppViewContainer"] .main .block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

h1 {
    color: #14243a !important;
    font-weight: 750 !important;
}

h2, h3 {
    color: #203b5c !important;
    font-weight: 650 !important;
}

[data-testid="stMetric"] {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    padding: 20px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(20, 36, 58, 0.04);
}

[data-testid="stMetricLabel"] {
    color: #64748b !important;
}

[data-testid="stMetricValue"] {
    color: #14243a !important;
}

[data-testid="stDataFrame"] {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
}

div[data-testid="stForm"] {
    background-color: #ffffff;
    padding: 20px;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
}

.stButton > button,
.stFormSubmitButton > button {
    background-color: #1769aa !important;
    color: #ffffff !important;
    border-radius: 8px;
    border: none;
    padding: 8px 20px;
    font-weight: 600;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background-color: #125486 !important;
    color: #ffffff !important;
}

div[data-testid="stTextArea"] textarea,
div[data-testid="stTextInput"] input {
    background-color: #ffffff;
    color: #14243a;
    border-radius: 8px;
}

[data-testid="stExpander"] {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

hr {
    border-color: #dce4ee;
}
</style>
""", unsafe_allow_html=True)


def fetch_complaints():
    try:
        response = requests.get(
            f"{API_URL}/complaints",
            timeout=10
        )
        response.raise_for_status()
        return response.json()["complaints"]
    except requests.RequestException:
        st.error("Cannot connect to CivicPulse API. Start the FastAPI server.")
        return None


def submit_complaint(complaint):
    try:
        response = requests.post(
            f"{API_URL}/predict",
            json={"complaint": complaint},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        st.error(f"Complaint submission failed: {error}")
        return None


def review_complaint(complaint_id, department, urgency, status):
    try:
        response = requests.put(
            f"{API_URL}/complaints/{complaint_id}/review",
            json={
                "department": department,
                "urgency": urgency,
                "status": status
            },
            timeout=10
        )
        response.raise_for_status()
        return True
    except requests.RequestException as error:
        st.error(f"Review failed: {error}")
        return False


def display_complaints_table(data):
    display_df = data[
        [
            "id",
            "complaint",
            "department",
            "urgency",
            "location",
            "status",
            "review_required"
        ]
    ].copy()

    display_df["review_required"] = display_df["review_required"].map(
        {True: "Yes", False: "No"}
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )


with st.sidebar:
    st.title("CivicPulse")
    st.caption("PUBLIC GRIEVANCE SYSTEM")
    st.divider()

    selected_page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Submit Complaint",
            "Priority Queue",
            "All Complaints",
            "Human Review",
            "Reports & Analytics"
        ],
        label_visibility="visible"
    )

    st.divider()
    st.caption("AI-powered civic administration")
    st.caption("Version 1.0")


page_details = {
    "Dashboard": (
        "Dashboard",
        "Overview of public complaints and department performance"
    ),
    "Submit Complaint": (
        "Submit Complaint",
        "Register a new public grievance"
    ),
    "Priority Queue": (
        "Priority Queue",
        "Complaints requiring special attention"
    ),
    "All Complaints": (
        "All Complaints",
        "Search and monitor registered complaints"
    ),
    "Human Review": (
        "Human Review",
        "Verify AI recommendations and update complaint status"
    ),
    "Reports & Analytics": (
        "Reports & Analytics",
        "Analyze complaint trends and department performance"
    )
}

page_title, page_caption = page_details[selected_page]

st.title(page_title)
st.caption(page_caption)

st.divider()

complaints = fetch_complaints()

if complaints is None:
    st.stop()

df = pd.DataFrame(complaints)

if not df.empty:
    df["review_required"] = df["review_required"].astype(bool)
    df["possible_safety_hazard"] = df["possible_safety_hazard"].astype(bool)

    total = len(df)
    pending = int(df["review_required"].sum())
    high_priority = int(df["urgency"].isin(["high", "critical"]).sum())
    resolved = int((df["status"] == "Resolved").sum())


if selected_page == "Dashboard":

    if df.empty:
        st.info("No complaints have been submitted yet.")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Complaints", 0)
        col2.metric("Pending Reviews", 0)
        col3.metric("High / Critical", 0)
        col4.metric("Resolved", 0)

    else:
        st.subheader("Dashboard Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Complaints", total)
        col2.metric("Pending Reviews", pending)
        col3.metric("High / Critical", high_priority)
        col4.metric("Resolved", resolved)

        st.divider()

        st.subheader("Complaint Analytics")

        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.write("Complaints by Department")
            st.bar_chart(df["department"].value_counts())

        with chart_col2:
            st.write("Complaints by Urgency")
            st.bar_chart(df["urgency"].value_counts())

        st.divider()

        st.subheader("Recent Complaints")

        recent_df = df.sort_values(
            by="id",
            ascending=False
        ).head(5)

        display_complaints_table(recent_df)


elif selected_page == "Submit Complaint":

    st.subheader("Register a New Complaint")

    with st.form("citizen_complaint_form"):
        citizen_complaint = st.text_area(
            "Describe your problem",
            placeholder="Example: There is a water leakage problem in Krishna Nagar.",
            height=150
        )

        submit_button = st.form_submit_button("Submit Complaint")

    if submit_button:
        if len(citizen_complaint.strip()) < 5:
            st.warning("Please enter a complaint with at least 5 characters.")
        else:
            result = submit_complaint(citizen_complaint.strip())

            if result:
                st.success(
                    f"Complaint submitted successfully! Ticket ID: {result['complaint_id']}"
                )

                st.subheader("AI Prediction Result")

                col1, col2 = st.columns(2)

                with col1:
                    st.write("Department")
                    st.info(result["department"])

                with col2:
                    st.write("Predicted Urgency")
                    st.info(result["urgency"].upper())

                st.write(f"Location: {result['location']}")

                if result["review_required"]:
                    st.warning("This complaint requires human review.")

                st.rerun()


elif selected_page == "Priority Queue":

    st.subheader("Complaints Requiring Attention")

    if df.empty:
        st.info("No complaints available.")

    else:
        priority_df = df[
            (df["urgency"].isin(["high", "critical"]))
            | df["possible_safety_hazard"]
            | df["review_required"]
        ].copy()

        urgency_order = {
            "critical": 0,
            "high": 1,
            "medium": 2,
            "low": 3
        }

        priority_df["priority_rank"] = (
            priority_df["urgency"].map(urgency_order).fillna(4)
        )

        priority_df = priority_df.sort_values(
            by=[
                "possible_safety_hazard",
                "priority_rank",
                "review_required"
            ],
            ascending=[False, True, False]
        )

        if priority_df.empty:
            st.success("No complaints currently require priority attention.")

        else:
            st.warning(
                f"{len(priority_df)} complaints require priority attention."
            )

            for _, complaint in priority_df.iterrows():
                with st.expander(
                    f"Ticket #{complaint['id']} | "
                    f"{complaint['urgency'].upper()} | "
                    f"{complaint['department']}"
                ):
                    st.write(complaint["complaint"])
                    st.write(f"Location: {complaint['location']}")
                    st.write(f"Status: {complaint['status']}")

                    if complaint["possible_safety_hazard"]:
                        st.error("Possible safety hazard detected")

                    if complaint["review_required"]:
                        st.warning("Human review required")

                    st.write(
                        f"Urgency confidence: "
                        f"{complaint['urgency_confidence']:.2%}"
                    )


elif selected_page == "All Complaints":

    st.subheader("Search & Filter Complaints")

    if df.empty:
        st.info("No complaints have been submitted yet.")

    else:
        search_query = st.text_input(
            "Search by Ticket ID, complaint, department or location",
            placeholder="Example: Krishna Nagar or water leakage"
        )

        filter_col1, filter_col2, filter_col3 = st.columns(3)

        with filter_col1:
            selected_department = st.selectbox(
                "Department",
                ["All"] + sorted(
                    df["department"].dropna().unique().tolist()
                )
            )

        with filter_col2:
            selected_urgency = st.selectbox(
                "Urgency",
                ["All", "low", "medium", "high", "critical"]
            )

        with filter_col3:
            selected_status = st.selectbox(
                "Status",
                ["All"] + sorted(
                    df["status"].dropna().unique().tolist()
                )
            )

        filtered_df = df.copy()

        if search_query.strip():
            query = search_query.strip().lower()

            filtered_df = filtered_df[
                filtered_df.apply(
                    lambda row: (
                        query in str(row["id"]).lower()
                        or query in str(row["complaint"]).lower()
                        or query in str(row["department"]).lower()
                        or query in str(row["location"]).lower()
                    ),
                    axis=1
                )
            ]

        if selected_department != "All":
            filtered_df = filtered_df[
                filtered_df["department"] == selected_department
            ]

        if selected_urgency != "All":
            filtered_df = filtered_df[
                filtered_df["urgency"] == selected_urgency
            ]

        if selected_status != "All":
            filtered_df = filtered_df[
                filtered_df["status"] == selected_status
            ]

        st.caption(
            f"Showing {len(filtered_df)} of {len(df)} complaints"
        )

        display_complaints_table(filtered_df)


elif selected_page == "Human Review":

    st.subheader("Pending Human Reviews")

    if df.empty:
        st.info("No complaints available.")

    else:
        pending_complaints = df[df["review_required"]]

        if pending_complaints.empty:
            st.success("There are no pending complaints to review.")

        else:
            selected_id = st.selectbox(
                "Select a complaint",
                pending_complaints["id"].tolist()
            )

            selected = pending_complaints[
                pending_complaints["id"] == selected_id
            ].iloc[0]

            st.subheader(f"Complaint #{selected_id}")

            st.info(selected["complaint"])

            st.write(f"Location: {selected['location']}")
            st.write(f"AI Department: {selected['department']}")
            st.write(f"AI Urgency: {selected['urgency']}")

            st.write(
                f"Department Confidence: "
                f"{selected['department_confidence']:.2%}"
            )

            st.write(
                f"Urgency Confidence: "
                f"{selected['urgency_confidence']:.2%}"
            )

            if selected["possible_safety_hazard"]:
                st.warning(
                    "Possible safety hazard detected. Review carefully."
                )

            departments = [
                "Electricity Department",
                "Water Supply Department",
                "Sanitation Department",
                "Roads Department",
                "Drainage Department",
                "Revenue Department",
                "Public Health Department",
                "Transport Department",
                "Welfare Department"
            ]

            department_index = (
                departments.index(selected["department"])
                if selected["department"] in departments
                else 0
            )

            urgency_options = [
                "low",
                "medium",
                "high",
                "critical"
            ]

            urgency_index = (
                urgency_options.index(selected["urgency"])
                if selected["urgency"] in urgency_options
                else 1
            )

            with st.form("review_form"):
                reviewed_department = st.selectbox(
                    "Confirm Department",
                    departments,
                    index=department_index
                )

                reviewed_urgency = st.selectbox(
                    "Confirm Urgency",
                    urgency_options,
                    index=urgency_index
                )

                reviewed_status = st.selectbox(
                    "Update Status",
                    ["Approved", "In Progress", "Resolved"]
                )

                submitted = st.form_submit_button(
                    "Submit Human Review"
                )

            if submitted:
                success = review_complaint(
                    int(selected_id),
                    reviewed_department,
                    reviewed_urgency,
                    reviewed_status
                )

                if success:
                    st.success("Complaint reviewed successfully.")
                    st.rerun()


elif selected_page == "Reports & Analytics":

    st.subheader("Complaint Reports")

    if df.empty:
        st.info("No data available for generating reports.")

    else:
        report_col1, report_col2 = st.columns(2)

        with report_col1:
            st.write("Department-wise Complaints")
            st.bar_chart(df["department"].value_counts())

        with report_col2:
            st.write("Urgency Distribution")
            st.bar_chart(df["urgency"].value_counts())

        st.divider()

        st.subheader("Status Distribution")
        st.bar_chart(df["status"].value_counts())

        st.divider()

        st.subheader("Summary Statistics")

        summary_col1, summary_col2, summary_col3 = st.columns(3)

        summary_col1.metric("Total Complaints", total)
        summary_col2.metric("Pending Reviews", pending)
        summary_col3.metric("Resolved Complaints", resolved)

        csv_data = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Complaint Report",
            data=csv_data,
            file_name="civicpulse_complaints_report.csv",
            mime="text/csv"
        )


st.divider()

st.caption("CivicPulse | AI recommendations require human verification.")
