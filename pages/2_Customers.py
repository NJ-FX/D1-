
import streamlit as st
import pandas as pd

from datetime import datetime, time

from database.connection import init_db
from services import customer_service
from services.reporting import ContactSummary, STAGES, contact_frame, reporting_stage


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Customers | D1",
    page_icon=":material/group:",
    layout="wide"
)

init_db()


st.title("Customers", anchor=False)
notice = st.session_state.pop("customer_notice", None)
if notice:
    st.success(notice)

all_customers = customer_service.get_customers(include_archived=True)


with st.expander(
    "Register new customer",
    icon=":material/person_add:",
    expanded=st.session_state.pop("open_registration", False) or not all_customers,
):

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
                STAGES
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
            width="stretch"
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

                    st.session_state.open_customer_id = customer_id
                    st.session_state.customer_notice = "Customer registered."
                    st.rerun()

                except ValueError as error:

                    st.error(str(error))


# ============================================================
# SEARCH AND FILTER
# ============================================================

requested_id = st.session_state.pop("open_customer_id", None)
if requested_id is not None:
    st.session_state.directory_search = ""
    st.session_state.directory_stage = "All"
    st.session_state.directory_archived = False

with st.expander("Customer directory", icon=":material/search:"):
    col1, col2, col3 = st.columns([2, 1, 1], vertical_alignment="bottom")
    search = col1.text_input(
        "Search customers", placeholder="Name, email or company", key="directory_search"
    )
    selected_status = col2.selectbox(
        "Filter by status", ["All", *STAGES], key="directory_stage"
    )
    show_archived = col3.checkbox("Show archived", key="directory_archived")
    customers = [c for c in all_customers if show_archived or not c.is_archived]
    filtered = customer_service.filter_customers(
        customers, status=selected_status, search=search
    )
    if filtered:
        table = pd.DataFrame([
            {
                "ID": c.id,
                "Customer": c.customer_name,
                "Company": c.company or "-",
                "Email": c.email or "-",
                "Status": reporting_stage(c.status),
                "Plan": c.plan or "-",
                "Revenue": f"€{c.revenue:,.2f}",
                "Next follow-up": c.next_follow_up,
                "Archived": c.is_archived,
            }
            for c in filtered
        ])
        st.dataframe(
            table, hide_index=True,
            alt="Contacts matching the directory filters and their next follow-up dates",
        )
    else:
        st.caption("No contacts match your search.")


# ============================================================
# INDIVIDUAL CUSTOMER PROFILE
# ============================================================

if filtered:
    customer_options = {f"{c.customer_name} (ID: {c.id})": c.id for c in filtered}
    if requested_id is not None:
        match = next(
            (label for label, cid in customer_options.items() if cid == requested_id), None
        )
        if match is None:
            st.warning("The requested customer is no longer available.")
            st.stop()
        st.session_state.profile_selection = match

    selected_customer = st.selectbox(
        "Select customer", list(customer_options), key="profile_selection", label_visibility="collapsed"
    )
    customer_id = customer_options[selected_customer]
    customer = customer_service.get_customer(customer_id)

    if customer:
        details, actions = st.columns([1, 1.25])
        with details.card("Customer profile", icon=":material/person:", elevated=True, border=True):
            st.subheader(customer.customer_name, anchor=False)
            with st.container(horizontal=True):
                st.badge(reporting_stage(customer.status), color="green")
                if customer.is_archived:
                    st.badge("Archived", color="gray")
                st.caption(customer.company or f"ID {customer.id}")
            st.text(customer.email or "No email recorded")
            st.text(customer.phone or "No phone recorded")
            st.divider(gap="xsmall")
            with st.container(gap=None):
                st.caption("Last contact")
                st.text(customer.last_contacted.strftime("%d %b %Y, %H:%M")
                        if customer.last_contacted else "No contact date recorded")
            with st.container(gap=None):
                st.caption("Next follow-up")
                st.text(customer.next_follow_up.strftime("%d %b %Y, %H:%M")
                        if customer.next_follow_up else "Not scheduled")

        with actions.card("Quick actions", elevated=True, border=True):
            record, schedule = st.tabs([
                ":material/call: Log interaction", ":material/event: Schedule follow-up"
            ])
            with record, st.form(f"activity_{customer.id}", border=False, clear_on_submit=True):
                interaction_type = st.selectbox(
                    "Interaction Type", ["Call", "Email", "Meeting", "Message", "Other"]
                )
                description = st.text_area(
                    "Description", height=80, placeholder="What happened? What did you agree to?"
                )
                if st.form_submit_button("Save Interaction", icon=":material/check:"):
                    try:
                        activity_id = customer_service.record_interaction(
                            customer.id, interaction_type, description
                        )
                        if activity_id:
                            st.session_state.customer_notice = "Interaction recorded."
                            st.rerun()
                        else:
                            st.error("Could not save this interaction.")
                    except ValueError as error:
                        st.error(str(error))

            with schedule, st.form(f"followup_{customer.id}", border=False):
                next_date = customer.next_follow_up
                followup_date = st.date_input(
                    "Follow-up Date", value=next_date.date() if next_date else "today"
                )
                followup_time = st.time_input(
                    "Follow-up Time", value=next_date.time() if next_date else time(10, 0)
                )
                if st.form_submit_button("Save Follow-up", icon=":material/check:"):
                    when = datetime.combine(followup_date, followup_time)
                    try:
                        if customer_service.update_customer(customer.id, {"next_follow_up": when}):
                            st.session_state.customer_notice = f"Follow-up set for {when:%d %b %Y, %H:%M}."
                            st.rerun()
                        else:
                            st.error("Could not schedule this follow-up.")
                    except ValueError as error:
                        st.error(str(error))

        with st.expander("Commercial information and notes", icon=":material/description:"):
            st.write("**Source:**", customer.acquisition_source or "-")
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

                current_status = reporting_stage(customer.status)
                statuses = STAGES if current_status in STAGES else (*STAGES, current_status)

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
                    width="stretch"
                )

                if save_changes:

                    try:

                        updates = {
                            "customer_name": edit_name,
                            "email": edit_email,
                            "phone": edit_phone,
                            "company": edit_company,
                            "acquisition_source": edit_source,
                            "plan": edit_plan,
                            "trading_markets": edit_markets,
                            "revenue": edit_revenue,
                            "notes": edit_notes,
                        }
                        # Preserve the stored spelling unless the stage changes.
                        if edit_status != current_status:
                            updates["status"] = edit_status

                        success = customer_service.update_customer(customer.id, updates)

                        if success:

                            st.session_state.customer_notice = "Customer updated."
                            st.rerun()

                        else:

                            st.error("Customer could not be updated.")

                    except ValueError as error:

                        st.error(str(error))

        st.subheader("Interaction history", anchor=False)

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

                    st.session_state.customer_notice = "Customer archived."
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

                    st.session_state.customer_notice = "Customer restored."
                    st.rerun()

elif all_customers:
    st.info("Open the customer directory to adjust your filters or show archived contacts.")
else:
    st.info("Register your first customer to get started.")


st.subheader("Contact totals", anchor=False)
summary = ContactSummary(contact_frame(all_customers))
archived = len(all_customers) - summary.total_contacts

with st.grid(4, min_column_width=160):
    st.metric("Total Contacts", summary.total_contacts)
    st.metric("Open Prospects", summary.open_prospects)
    st.metric("Converted Customers", summary.converted_customers)
    st.metric("Archived", archived)
