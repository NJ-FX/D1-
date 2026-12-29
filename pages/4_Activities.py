import pandas as pd
import streamlit as st

from database.connection import init_db
from services import customer_service


st.set_page_config(
    page_title="Activities | D1",
    page_icon="📅",
    layout="wide",
)

init_db()


st.markdown(
    """
    <style>
    .stApp {
        background-color: #0A0A0A;
        color: #E8E8E8;
    }

    [data-testid="stSidebar"] {
        background-color: #111111;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 2rem;
    }

    .section-label {
        color: #A0A0A0;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="section-label">D1 / CLIENT MANAGEMENT</div>',
    unsafe_allow_html=True,
)
st.title("Activities")
st.caption("Record customer interactions and review contact history.")

customers = customer_service.get_customers(include_archived=True)

if not customers:
    st.info("Register a customer before logging an activity.")
    st.stop()

customer_options = {
    f"{customer.customer_name} (ID: {customer.id})": customer.id
    for customer in customers
}

st.divider()

left, right = st.columns([1, 1.5])

with left:
    st.subheader("Log an Interaction")

    with st.form("new_activity_form", clear_on_submit=True):
        customer_label = st.selectbox(
            "Customer",
            list(customer_options.keys()),
            key="activity_form_customer",
        )

        interaction_type = st.selectbox(
            "Interaction Type",
            ["Call", "Email", "Meeting", "Message", "Other"],
        )

        description = st.text_area(
            "Notes",
            placeholder="What was discussed? Add useful follow-up context.",
            height=150,
        )

        submitted = st.form_submit_button(
            "Save Interaction",
            width="stretch",
        )

    if submitted:
        try:
            activity_id = customer_service.record_interaction(
                customer_options[customer_label],
                interaction_type,
                description,
            )

            if activity_id is not None:
                st.success("Interaction saved.")
                st.rerun()

            st.error("The interaction could not be saved.")

        except ValueError as error:
            st.error(str(error))

with right:
    st.subheader("Interaction History")

    selected_label = st.selectbox(
        "View customer history",
        list(customer_options.keys()),
        key="activity_history_customer",
    )

    activity_filter = st.selectbox(
        "Filter by interaction type",
        ["All", "Call", "Email", "Meeting", "Message", "Other"],
    )

    search = st.text_input(
        "Search interaction notes",
        placeholder="Search the selected customer's history...",
    )

    history = customer_service.get_interaction_history(
        customer_options[selected_label]
    )

    if activity_filter != "All":
        history = [
            activity
            for activity in history
            if activity.activity_type == activity_filter
        ]

    search_term = search.strip().casefold()

    if search_term:
        history = [
            activity
            for activity in history
            if search_term in activity.description.casefold()
            or search_term in activity.activity_type.casefold()
        ]

    if history:
        rows = []

        for activity in history:
            created_at = activity.created_at
            date_label = (
                created_at.strftime("%Y-%m-%d %H:%M")
                if created_at
                else "—"
            )

            rows.append(
                {
                    "Date": date_label,
                    "Type": activity.activity_type,
                    "Notes": activity.description,
                }
            )

        st.caption(f"{len(rows)} interaction(s)")
        st.dataframe(
            pd.DataFrame(rows),
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No interactions match these filters.")

st.divider()
st.caption("D1 CUSTOMER LOGBOOK · ACTIVITIES")