
import streamlit as st
import pandas as pd
import plotly.express as px

from database.connection import init_db
from services import customer_service
from services.reporting import (
    FUNNEL_STAGES, STAGES, ContactSummary, contact_frame, reporting_stage,
)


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

summary = ContactSummary(contact_frame(customers))

# ============================================================
# 6. PIPELINE METRICS
# ============================================================

st.markdown(
    '<div class="section-label">PIPELINE PERFORMANCE</div>',
    unsafe_allow_html=True
)

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Contacts", summary.total_contacts)
c2.metric("Open Prospects", summary.open_prospects)
c3.metric("Converted Customers", summary.converted_customers)
c4.metric("Conversion Rate", f"{summary.conversion_rate:.1f}%")

st.divider()


# ============================================================
# 7. SALES FUNNEL
# ============================================================

st.subheader("Sales Funnel")

stage_data = summary.stage_data()

left, right = st.columns([1.5, 1])

with left:

    fig = px.funnel(
        stage_data[stage_data["Stage"].isin(FUNNEL_STAGES)],
        x="Contacts",
        y="Stage",
        title="Contact Progression"
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce3ed",
        margin=dict(t=40, b=20, l=20, r=20)
    )

    st.plotly_chart(
        fig,
        alt="Contacts in each open stage and the Customer stage",
    )

with right:

    st.markdown("### Stage Distribution")

    for stage, count in summary.stage_counts.items():
        st.write(f"**{stage}**")
        st.progress(count / summary.total_contacts if summary.total_contacts else 0)
        st.caption(f"{count} contact" if count == 1 else f"{count} contacts")

st.divider()


# ============================================================
# 8. PIPELINE DIRECTORY
# ============================================================

st.subheader("Pipeline Directory")

col1, col2 = st.columns([2, 1])

with col1:

    search = st.text_input(
        "Search contacts",
        placeholder="Search by name, email or company..."
    )

with col2:

    selected_stage = st.selectbox(
        "Filter by stage",
        ["All", *STAGES]
    )

filtered = customer_service.filter_customers(
    customers, status=selected_stage, search=search
)

if filtered:

    table_data = []

    for customer in filtered:

        table_data.append({
            "ID": customer.id,
            "Customer": customer.customer_name,
            "Company": customer.company or "-",
            "Stage": reporting_stage(customer.status),
            "Subscription": customer.plan or "-",
            "Revenue": f"€{customer.revenue:,.2f}"
        })

    df = pd.DataFrame(table_data)

    st.dataframe(
        df,
        alt="Contacts matching the pipeline filters and their current stages",
        hide_index=True
    )

else:

    st.info("No contacts match your filters.")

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

    # Refresh the stage default when the selected contact changes.
    selected_customer = st.selectbox(
        "Select customer",
        list(customer_options.keys())
    )
    customer_id = customer_options[selected_customer]
    current_customer = next(c for c in customers if c.id == customer_id)
    current_stage = reporting_stage(current_customer.status)
    stages = STAGES if current_stage in STAGES else (*STAGES, current_stage)

    with st.form("update_pipeline_stage"):

        new_stage = st.selectbox(
            "New sales stage",
            stages,
            index=stages.index(current_stage),
            key=f"pipeline_stage_{customer_id}"
        )

        update_stage = st.form_submit_button(
            "Update Sales Stage",
            width="stretch"
        )

        if update_stage:

            if new_stage == current_stage:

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
