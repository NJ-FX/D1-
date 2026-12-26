
import streamlit as st
import pandas as pd

from datetime import datetime, time

from database.connection import init_db
from database import repository
from services import customer_service


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Customers | D1",
    page_icon="👥",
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

.customer-card {
    background: #121923;
    border: 1px solid #263243;
    border-radius: 12px;
    padding: 18px;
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

with st.sidebar:

    st.markdown("## D1")
    st.caption("CUSTOMER INTELLIGENCE")
    st.divider()

    st.page_link("app.py", label="Dashboard", icon="📊")
    st.page_link("pages/2_Customers.py", label="Customers", icon="👥")
    st.page_link("pages/3_Sales_Pipeline.py", label="Sales Pipeline", icon="🎯")
    st.page_link("pages/4_Activities.py", label="Activities", icon="📅")
    st.page_link("pages/5_Analytics.py", label="Analytics", icon="📈")
    st.page_link("pages/6_AI_Assistant.py", label="AI Assistant", icon="🤖")

    st.divider()
    st.caption("D1 INTERNAL MANAGEMENT")


# ============================================================
# 4. HEADER
# ============================================================

st.markdown(
    '<div class="section-label">D1 / CLIENT MANAGEMENT</div>',
    unsafe_allow_html=True
)

st.title("Customers")
st.caption("Manage prospects, clients and customer relationships.")

customers = customer_service.get_customers()


# ============================================================
# 5. METRICS
# ============================================================

total = len(customers)

active = sum(
    1 for c in customers
    if c.status.lower() in ["customer", "active client", "closed client"]
)

leads = sum(
    1 for c in customers
    if c.status.lower() in ["new lead", "contacted", "qualified"]
)

archived = len(
    customer_service.get_customers(include_archived=True)
) - total

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Contacts", total)
c2.metric("Active Clients", active)
c3.metric("Open Prospects", leads)
c4.metric("Archived", archived)

st.divider()


# ============================================================
# 6. CUSTOMER REGISTRATION
# ============================================================

with st.expander("＋ Register New Customer", expanded=False):

    with st.form("new_customer_form"):

        st.subheader("Customer Information")

        col1, col2 = st.columns(2)

        with col1:

            name = st.text_input("Full Name *")
            email = st.text_input("Email Address")
            phone = st.text_input("Phone Number")
            company = st.text_input("Company")

        with col2:

            status = st.selectbox(
                "Customer Status",
                [
                    "New Lead",
                    "Contacted",
                    "Qualified",
                    "Trial",
                    "Customer",
                    "Lost"
                ]
            )

            source = st.selectbox(
                "Acquisition Source",
                [
                    "Personal Network",
                    "Referral",
                    "Social Media",
                    "Website",
                    "Cold Outreach",
                    "Other"
                ]
            )

            plan = st.selectbox(
                "Subscription Interest",
                [
                    "Undecided",
                    "Free Trial",
                    "Basic",
                    "Premium",
                    "Professional",
                    "Other"
                ]
            )

        st.subheader("Trading Information")

        markets = st.text_input(
            "Trading Markets",
            placeholder="Forex, Indices, Copper, Wheat, Coffee..."
        )

        notes = st.text_area(
            "Initial Notes",
            placeholder="Trading experience, requirements, interests..."
        )

        submitted = st.form_submit_button(
            "Register Customer",
            use_container_width=True
        )

        if submitted:

            if not name.strip():

                st.error("Customer name is required.")

            else:

                try:

                    customer_id = customer_service.create_customer({
                        "customer_name": name,
                        "email": email or None,
                        "phone": phone or None,
                        "company": company or None,
                        "status": status,
                        "acquisition_source": source,
                        "plan": plan,
                        "trading_markets": markets,
                        "notes": notes,
                    })

                    st.success(
                        f"Customer registered successfully. ID: {customer_id}"
                    )

                    st.rerun()

                except ValueError as error:

                    st.error(str(error))


# ============================================================
# 7. SEARCH AND FILTER
# ============================================================

st.subheader("Customer Directory")

col1, col2, col3 = st.columns([2, 1, 1])

with col1:

    search = st.text_input(
        "Search customers",
        placeholder="Search name, email or company..."
    )

with col2:

    selected_status = st.selectbox(
        "Filter by status",
        [
            "All",
            "New Lead",
            "Contacted",
            "Qualified",
            "Trial",
            "Customer",
            "Lost"
        ]
    )

with col3:

    show_archived = st.checkbox("Show archived")


customers = customer_service.get_customers(
    include_archived=show_archived
)

filtered = customer_service.filter_customers(
    customers,
    status=selected_status,
    search=search
)


# ============================================================
# 8. CUSTOMER TABLE
# ============================================================

if filtered:

    table_data = []

    for customer in filtered:

        table_data.append({
            "ID": customer.id,
            "Customer": customer.customer_name,
            "Company": customer.company or "-",
            "Email": customer.email or "-",
            "Status": customer.status,
            "Plan": customer.plan or "-",
            "Revenue": f"€{customer.revenue:,.2f}",
        })

    df = pd.DataFrame(table_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No customers match your search.")


# ============================================================
# 9. INDIVIDUAL CUSTOMER PROFILE
# ============================================================

st.divider()

st.subheader("Customer Profile")

if customers:

    customer_options = {
        f"{c.customer_name} (ID: {c.id})": c.id
        for c in customers
    }

    selected_customer = st.selectbox(
        "Select customer",
        list(customer_options.keys())
    )

    customer_id = customer_options[selected_customer]

    customer = customer_service.get_customer(customer_id)

    if customer:

        col1, col2 = st.columns([1, 1])

        with col1:

            st.markdown("### Customer Details")

            st.write("**Name:**", customer.customer_name)
            st.write("**Company:**", customer.company or "-")
            st.write("**Email:**", customer.email or "-")
            st.write("**Phone:**", customer.phone or "-")
            st.write("**Status:**", customer.status)
            st.write("**Source:**", customer.acquisition_source or "-")

        with col2:

            st.markdown("### Commercial Information")

            st.write("**Subscription:**", customer.plan or "-")
            st.write("**Markets:**", customer.trading_markets or "-")
            st.write("**Revenue:**", f"€{customer.revenue:,.2f}")
            st.write("**Notes:**", customer.notes or "-")

        # ----------------------------------------------------
        # EDIT CUSTOMER
        # ----------------------------------------------------

        with st.expander("Edit Customer Information"):

            with st.form(f"edit_customer_{customer.id}"):

                edit_name = st.text_input(
                    "Full Name",
                    value=customer.customer_name
                )

                edit_email = st.text_input(
                    "Email",
                    value=customer.email or ""
                )

                edit_phone = st.text_input(
                    "Phone",
                    value=customer.phone or ""
                )

                edit_company = st.text_input(
                    "Company",
                    value=customer.company or ""
                )

                statuses = [
                    "New Lead",
                    "Contacted",
                    "Qualified",
                    "Trial",
                    "Customer",
                    "Lost"
                ]

                current_status = (
                    customer.status
                    if customer.status in statuses
                    else "New Lead"
                )

                edit_status = st.selectbox(
                    "Status",
                    statuses,
                    index=statuses.index(current_status)
                )

                edit_source = st.text_input(
                    "Acquisition Source",
                    value=customer.acquisition_source or ""
                )

                edit_plan = st.text_input(
                    "Subscription",
                    value=customer.plan or ""
                )

                edit_markets = st.text_input(
                    "Trading Markets",
                    value=customer.trading_markets or ""
                )

                edit_revenue = st.number_input(
                    "Revenue (€)",
                    min_value=0.0,
                    value=float(customer.revenue or 0),
                    step=10.0
                )

                edit_notes = st.text_area(
                    "Notes",
                    value=customer.notes or ""
                )

                save_changes = st.form_submit_button(
                    "Save Changes",
                    use_container_width=True
                )

                if save_changes:

                    try:

                        success = customer_service.update_customer(
                            customer.id,
                            {
                                "customer_name": edit_name,
                                "email": edit_email,
                                "phone": edit_phone,
                                "company": edit_company,
                                "status": edit_status,
                                "acquisition_source": edit_source,
                                "plan": edit_plan,
                                "trading_markets": edit_markets,
                                "revenue": edit_revenue,
                                "notes": edit_notes,
                            }
                        )

                        if success:

                            st.success("Customer updated successfully.")
                            st.rerun()

                        else:

                            st.error("Customer could not be updated.")

                    except ValueError as error:

                        st.error(str(error))

        # ----------------------------------------------------
        # FOLLOW-UP SCHEDULING
        # ----------------------------------------------------

        with st.expander("Schedule Follow-up"):

            with st.form(f"followup_{customer.id}"):

                followup_date = st.date_input(
                    "Follow-up Date"
                )

                followup_time = st.time_input(
                    "Follow-up Time",
                    value=time(10, 0)
                )

                save_followup = st.form_submit_button(
                    "Save Follow-up"
                )

                if save_followup:

                    followup_datetime = datetime.combine(
                        followup_date,
                        followup_time
                    )

                    success = customer_service.update_customer(
                        customer.id,
                        {"next_follow_up": followup_datetime}
                    )

                    if success:

                        st.success("Follow-up scheduled.")
                        st.rerun()

        # ----------------------------------------------------
        # INTERACTION HISTORY
        # ----------------------------------------------------

        st.markdown("### Interaction History")

        with st.expander("＋ Record Interaction"):

            with st.form(f"activity_{customer.id}"):

                interaction_type = st.selectbox(
                    "Interaction Type",
                    ["Call", "Email", "Meeting", "Message", "Other"]
                )

                description = st.text_area(
                    "Description",
                    placeholder="What happened during this interaction?"
                )

                save_activity = st.form_submit_button(
                    "Save Interaction"
                )

                if save_activity:

                    try:

                        customer_service.record_interaction(
                            customer.id,
                            interaction_type,
                            description
                        )

                        customer_service.update_customer(
                            customer.id,
                            {"last_contacted": datetime.now()}
                        )

                        st.success("Interaction recorded.")
                        st.rerun()

                    except ValueError as error:

                        st.error(str(error))

        activities = customer_service.get_interaction_history(
            customer.id
        )

        if activities:

            for activity in activities:

                st.markdown(
                    f"**{activity.activity_type}** · "
                    f"{activity.created_at.strftime('%d %b %Y %H:%M')}"
                )

                st.write(activity.description)
                st.divider()

        else:

            st.caption("No interactions recorded yet.")

        # ----------------------------------------------------
        # ARCHIVING
        # ----------------------------------------------------

        with st.expander("Customer Management"):

            if not customer.is_archived:

                if st.button(
                    "Archive Customer",
                    key=f"archive_{customer.id}"
                ):

                    customer_service.archive_customer(customer.id)

                    st.success("Customer archived.")
                    st.rerun()

            else:

                if st.button(
                    "Restore Customer",
                    key=f"restore_{customer.id}"
                ):

                    customer_service.update_customer(
                        customer.id,
                        {"is_archived": False}
                    )

                    st.success("Customer restored.")
                    st.rerun()

else:

    st.info("Register your first customer to get started.")
