import pandas as pd
import streamlit as st

from database.connection import init_db
from services import customer_service, sales_assistant_service


st.set_page_config(
    page_title="Sales Assistant | D1",
    page_icon="🧭",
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
st.title("Sales Assistant")
st.caption(
    "A rules-based view of follow-ups, next steps, and outreach templates."
)
st.info(
    "This assistant uses recorded customer stages and dates. "
    "It does not interpret notes, call an AI model, or send messages."
)


customers = customer_service.get_customers()

if not customers:
    st.info("Add customer records to build the follow-up queue.")
    st.stop()


queue = sales_assistant_service.build_action_queue(customers)

if not queue:
    st.info("There are no active customer records to review.")
    st.stop()


urgent_count = sum(row["priority"] == "Urgent" for row in queue)
high_count = sum(row["priority"] == "High" for row in queue)
attention_count = sum(
    row["priority"] in {"Needs attention", "Needs scheduling"}
    for row in queue
)
on_track_count = sum(row["priority"] == "On track" for row in queue)


st.markdown(
    '<div class="section-label">FOLLOW-UP OVERVIEW</div>',
    unsafe_allow_html=True,
)

metric1, metric2, metric3, metric4 = st.columns(4)
metric1.metric("Overdue", urgent_count)
metric2.metric("High Priority", high_count)
metric3.metric("Needs Review", attention_count)
metric4.metric("On Track", on_track_count)


with st.expander("How priorities are calculated"):
    st.markdown(
        """
        - **Urgent:** the recorded follow-up date has passed.
        - **High:** a follow-up is due within seven days, or a new lead has
          no contact date recorded.
        - **Needs attention:** the contact date is missing or has not been
          updated within the configured 14-day period.
        - **Needs scheduling:** there is no follow-up date.
        - **On track:** no overdue follow-up is recorded.
        """
    )


st.divider()
st.subheader("Follow-up Queue")

filter_col, search_col = st.columns([1, 2])

with filter_col:
    selected_priority = st.selectbox(
        "Filter by priority",
        [
            "All",
            "Urgent",
            "High",
            "Needs attention",
            "Needs scheduling",
            "On track",
        ],
    )

with search_col:
    search_term = st.text_input(
        "Search customers",
        placeholder="Search by name, company, or stage...",
    )


visible_queue = queue

if selected_priority != "All":
    visible_queue = [
        row
        for row in visible_queue
        if row["priority"] == selected_priority
    ]

search_term = search_term.strip().casefold()

if search_term:
    visible_queue = [
        row
        for row in visible_queue
        if search_term
        in " ".join(
            [
                row["customer_name"],
                row["company"],
                row["status"],
                row["priority"],
                row["reason"],
            ]
        ).casefold()
    ]


if visible_queue:
    queue_table = pd.DataFrame(visible_queue)[
        [
            "customer_name",
            "company",
            "status",
            "priority",
            "reason",
            "next_follow_up",
            "next_step",
        ]
    ].rename(
        columns={
            "customer_name": "Customer",
            "company": "Company",
            "status": "Stage",
            "priority": "Priority",
            "reason": "Why it appears here",
            "next_follow_up": "Next Follow-up",
            "next_step": "Suggested Next Step",
        }
    )

    st.dataframe(
        queue_table,
        width="stretch",
        hide_index=True,
    )
else:
    st.info("No customers match these filters.")


st.divider()
st.subheader("Customer Guidance")

active_customers = [
    customer
    for customer in customers
    if str(getattr(customer, "status", "") or "").strip().casefold()
    != "lost"
    and not bool(getattr(customer, "is_archived", False))
]

if not active_customers:
    st.info("There are no active customers to show.")
    st.stop()


customer_options = {
    f"{customer.customer_name} (ID: {customer.id})": customer
    for customer in active_customers
}

selected_label = st.selectbox(
    "Choose a customer",
    list(customer_options.keys()),
)
selected_customer = customer_options[selected_label]

selected_row = next(
    (
        row
        for row in queue
        if row["customer_id"] == selected_customer.id
    ),
    None,
)

if selected_row:
    detail1, detail2, detail3 = st.columns(3)
    detail1.metric("Priority", selected_row["priority"])
    detail2.metric("Stage", selected_row["status"])
    detail3.metric("Next Follow-up", selected_row["next_follow_up"])

    st.markdown("**Why this record has this priority**")
    st.write(selected_row["reason"])

    st.markdown("**Suggested next step**")
    st.write(selected_row["next_step"])


st.divider()
st.subheader("Editable Outreach Template")

template = sales_assistant_service.build_outreach_template(
    selected_customer
)

st.caption(
    "This is a fixed template based on the customer’s stage. "
    "Edit and review it before use; this page does not send or save it."
)

st.text_input(
    "Subject",
    value=template["subject"],
    key=f"sales_assistant_subject_{selected_customer.id}",
)

st.text_area(
    "Message",
    value=template["body"],
    height=220,
    key=f"sales_assistant_body_{selected_customer.id}",
)

st.divider()
st.caption("D1 CUSTOMER LOGBOOK · SALES ASSISTANT")