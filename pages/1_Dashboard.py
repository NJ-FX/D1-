from datetime import date

import plotly.express as px
import streamlit as st

from database.connection import init_db
from services.customer_service import get_customers
from services.reporting import ContactSummary, contact_frame, reporting_stage
from services.sales_assistant_service import build_action_queue


init_db()
records = get_customers()
customers = contact_frame(records, "customer_name", "company", "plan", "date_added")
summary = ContactSummary(customers)
today = date.today()

with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Dashboard", anchor=False)
    if st.button("Add customer", icon=":material/person_add:"):
        st.session_state.open_registration = True
        st.switch_page("pages/2_Customers.py")

with st.grid(3, min_column_width=175):
    st.metric("Total Contacts", summary.total_contacts)
    st.metric("Open Prospects", summary.open_prospects)
    st.metric("Converted Customers", summary.converted_customers)

queue = [
    item for item in build_action_queue(records, today=today)
    if item["priority"] != "On track"
]
due = sum(
    1 for item in queue
    if item["days_until_follow_up"] is not None and item["days_until_follow_up"] <= 0
)

left, right = st.columns([1.7, 1])
with left.card(
    "Follow-ups",
    icon=":material/calendar_today:",
    elevated=True, border=True,
    caption=f"{today:%A, %d %B}  ·  {due} due today or overdue",
):
    if not queue:
        st.caption("No contacts need attention today.")
    for item in queue[:4]:
        days = item["days_until_follow_up"]
        if days is not None and days < 0:
            label, color = f"{-days}d overdue", "red"
        elif days == 0:
            label, color = "Due today", "green"
        elif days is not None and days <= 7:
            label, color = f"Due in {days}d", "gray"
        elif item["last_contacted"] == "Not recorded":
            is_lead = reporting_stage(item["status"]) == "New Lead"
            label = "First contact" if is_lead else "Check history"
            color = "gray"
        elif item["priority"] == "Needs scheduling":
            label, color = "Set a date", "gray"
        else:
            label, color = "Check in", "gray"

        name, timing, action = st.columns([2, 1.4, 1.3], vertical_alignment="center")
        with name.container(gap=None):
            st.text(item["customer_name"])
            company = item["company"] or f"ID {item['customer_id']}"
            st.caption(f"{reporting_stage(item['status'])} · {company}")
        timing.badge(label, color=color)
        if action.button("Open profile", key=f"profile_{item['customer_id']}", wrap=True):
            st.session_state.open_customer_id = item["customer_id"]
            st.switch_page("pages/2_Customers.py")

    st.space("stretch")
    queue_link = "View full queue"
    if len(queue) > 4:
        queue_link += f" · {len(queue) - 4} more need attention"
    st.page_link("pages/6_Sales_Assistant.py", label=queue_link,
                 icon=":material/arrow_forward:", icon_position="right")

with right.card("Sales pipeline", elevated=True, border=True):
    st.caption(f"Conversion Rate: {summary.conversion_rate:.1f}% of total contacts")
    if customers.empty:
        st.caption("Add a contact to see the pipeline.")
    else:
        pipeline = summary.stage_data()
        pipeline = pipeline[pipeline["Contacts"] > 0]
        # Keep the stage counts readable without relying on color or hover.
        pipeline["Label"] = pipeline["Stage"] + " · " + pipeline["Contacts"].astype(str)
        fig = px.pie(pipeline, names="Label", values="Contacts", hole=0.94)
        fig.update_traces(
            textinfo="none", sort=False,
            marker_colors=st.get_option("theme.chartCategoricalColors"),
            marker_line_width=0,
        )
        fig.update_layout(
            height=230,
            margin=dict(t=4, b=4, l=0, r=0),
            legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.06),
            annotations=[
                dict(text=f"<b>{summary.total_contacts}</b>", x=0.5, y=0.56,
                     xanchor="center", yanchor="middle", showarrow=False,
                     font_size=40, font_color=st.get_option("theme.textColor")),
                dict(text="contact" if summary.total_contacts == 1 else "contacts",
                     x=0.5, y=0.33, xanchor="center", yanchor="middle",
                     showarrow=False, font_size=12),
            ],
        )
        breakdown = ", ".join(
            f"{row.Stage} {row.Contacts}" for row in pipeline.itertuples()
        )
        st.plotly_chart(fig, alt=f"Contacts by sales stage. {breakdown}")

    st.space("stretch")
    st.page_link("pages/3_Sales_Pipeline.py", label="Open sales pipeline",
                 icon=":material/arrow_forward:", icon_position="right")

with st.grid(2, min_column_width=225):
    st.metric("Recorded Customer Revenue", f"€{summary.customer_revenue:,.2f}")
    st.metric("Average Customer Revenue", f"€{summary.average_revenue:,.2f}")

with st.card("Contact overview", elevated=True, border=True) as overview:
    overview.header_extras.page_link("pages/2_Customers.py", label="Manage customers")
    if customers.empty:
        st.caption("Your contacts will appear here.")
    else:
        display_df = customers[[
            "customer_name", "company", "status", "plan", "revenue", "date_added"
        ]].rename(columns={
            "customer_name": "Contact",
            "company": "Company",
            "status": "Status",
            "plan": "Subscription",
            "revenue": "Revenue (€)",
            "date_added": "Date Added",
        })
        st.dataframe(
            display_df,
            alt="Contacts with current stage, subscription, revenue and date added",
            hide_index=True,
        )
