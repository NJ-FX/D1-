
import streamlit as st
import pandas as pd
import plotly.express as px

from database.connection import init_db
from services import customer_service


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Sales Pipeline | D1",
    page_icon="🎯",
    layout="wide"
)

init_db()


# ============================================================
# 2. DESIGN
# ============================================================

st.markdown("""
<style>
.stApp {
    background-color: #0b0e13;
    color: #e8edf5;
}

[data-testid="stSidebar"] {
    background-color: #10151d;
}

.block-container {
    max-width: 1500px;
    padding-top: 2rem;
}

.pipeline-card {
    background: #121923;
    border: 1px solid #263243;
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 12px;
}

.section-label {
    color: #8492a6;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# 3. NAVIGATION
# ============================================================

# 4. HEADER
# ============================================================

st.markdown(
    '<div class="section-label">D1 / SALES MANAGEMENT</div>',
    unsafe_allow_html=True
)

st.title("Sales Pipeline")
st.caption("Monitor prospects and manage customer acquisition.")

st.divider()


# ============================================================
# 5. LOAD CUSTOMER DATA
# ============================================================

customers = customer_service.get_customers()

STAGES = [
    "New Lead",
    "Contacted",
    "Qualified",
    "Trial",
    "Customer",
    "Lost"
]

active_customers = [
    customer for customer in customers
    if customer.status != "Lost"
]

total = len(customers)
new_leads = sum(c.status == "New Lead" for c in customers)
contacted = sum(c.status == "Contacted" for c in customers)
qualified = sum(c.status == "Qualified" for c in customers)
trials = sum(c.status == "Trial" for c in customers)
converted = sum(c.status == "Customer" for c in customers)
lost = sum(c.status == "Lost" for c in customers)

conversion_rate = (
    converted / total * 100
    if total > 0 else 0
)


# ============================================================
# 6. PIPELINE METRICS
# ============================================================

st.markdown(
    '<div class="section-label">PIPELINE PERFORMANCE</div>',
    unsafe_allow_html=True
)

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Prospects", total)
c2.metric("Active Opportunities", len(active_customers))
c3.metric("Converted Customers", converted)
c4.metric("Conversion Rate", f"{conversion_rate:.1f}%")

st.divider()


# ============================================================
# 7. SALES FUNNEL
# ============================================================

st.subheader("Sales Funnel")

stage_data = pd.DataFrame({
    "Stage": [
        "New Lead",
        "Contacted",
        "Qualified",
        "Trial",
        "Customer",
        "Lost"
    ],
    "Customers": [
        new_leads,
        contacted,
        qualified,
        trials,
        converted,
        lost
    ]
})

left, right = st.columns([1.5, 1])

with left:

    fig = px.funnel(
        stage_data[stage_data["Stage"] != "Lost"],
        x="Customers",
        y="Stage",
        title="Customer Progression"
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce3ed",
        margin=dict(t=40, b=20, l=20, r=20)
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

with right:

    st.markdown("### Stage Distribution")

    for stage, count in zip(
        stage_data["Stage"],
        stage_data["Customers"]
    ):

        st.write(f"**{stage}**")

        st.progress(
            count / total if total > 0 else 0
        )

        st.caption(f"{count} prospects")

st.divider()


# ============================================================
# 8. PIPELINE DIRECTORY
# ============================================================

st.subheader("Pipeline Directory")

col1, col2 = st.columns([2, 1])

with col1:

    search = st.text_input(
        "Search prospects",
        placeholder="Search by name, email or company..."
    )

with col2:

    selected_stage = st.selectbox(
        "Filter by stage",
        ["All"] + STAGES
    )

filtered = customers

if selected_stage != "All":

    filtered = [
        c for c in filtered
        if c.status == selected_stage
    ]

if search:

    term = search.lower().strip()

    filtered = [
        c for c in filtered
        if term in c.customer_name.lower()
        or term in (c.email or "").lower()
        or term in (c.company or "").lower()
    ]


if filtered:

    table_data = []

    for customer in filtered:

        table_data.append({
            "ID": customer.id,
            "Customer": customer.customer_name,
            "Company": customer.company or "-",
            "Stage": customer.status,
            "Subscription": customer.plan or "-",
            "Revenue": f"€{customer.revenue:,.2f}"
        })

    df = pd.DataFrame(table_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No prospects match your filters.")

st.divider()


# ============================================================
# 9. UPDATE CUSTOMER STAGE
# ============================================================

st.subheader("Update Sales Stage")

if customers:

    customer_options = {
        f"{c.customer_name} (ID: {c.id})": c.id
        for c in customers
    }

    with st.form("update_pipeline_stage"):

        selected_customer = st.selectbox(
            "Select customer",
            list(customer_options.keys())
        )

        customer_id = customer_options[selected_customer]

        current_customer = next(
            c for c in customers
            if c.id == customer_id
        )

        current_stage = (
            current_customer.status
            if current_customer.status in STAGES
            else "New Lead"
        )

        new_stage = st.selectbox(
            "New sales stage",
            STAGES,
            index=STAGES.index(current_stage)
        )

        update_stage = st.form_submit_button(
            "Update Sales Stage",
            use_container_width=True
        )

        if update_stage:

            if new_stage == current_customer.status:

                st.info("The customer is already in this stage.")

            else:

                success = customer_service.update_customer(
                    customer_id,
                    {"status": new_stage}
                )

                if success:

                    st.success(
                        f"{current_customer.customer_name} moved to {new_stage}."
                    )

                    st.rerun()

                else:

                    st.error("Could not update the customer's stage.")

else:

    st.info("Register customers before managing the sales pipeline.")

st.divider()


# ============================================================
# 10. FOOTER
# ============================================================

st.caption(
    "D1 CUSTOMER LOGBOOK · SALES PIPELINE · DEVELOPMENT VERSION 0.1.0"
)
