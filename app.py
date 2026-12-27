import streamlit as st


st.set_page_config(
    page_title="D1 | Customer Logbook",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


dashboard = st.Page(
    "pages/1_Dashboard.py",
    title="Dashboard",
    icon="📊",
    default=True,
)
customers = st.Page(
    "pages/2_Customers.py",
    title="Customers",
    icon="👥",
)
sales = st.Page(
    "pages/3_Sales_Pipeline.py",
    title="Sales Pipeline",
    icon="🎯",
)
activities = st.Page(
    "pages/4_Activities.py",
    title="Activities",
    icon="📅",
)
analytics = st.Page(
    "pages/5_Analytics.py",
    title="Analytics",
    icon="📈",
)
sales_assistant = st.Page(
    "pages/6_Sales_Assistant.py",
    title="Sales Assistant",
    icon="🧭",
)
data_export = st.Page(
    "pages/7_Data_Export.py",
    title="Data Export",
    icon="📥",
)


pg = st.navigation(
    [
        dashboard,
        customers,
        sales,
        activities,
        analytics,
        sales_assistant,
        data_export,
    ],
    position="hidden",
)


with st.sidebar:
    st.markdown("### Navigation")
    st.page_link(dashboard, label="Dashboard", icon="📊")
    st.page_link(customers, label="Customers", icon="👥")
    st.page_link(sales, label="Sales Pipeline", icon="🎯")
    st.page_link(activities, label="Activities", icon="📅")
    st.page_link(analytics, label="Analytics", icon="📈")
    st.page_link(sales_assistant, label="Sales Assistant", icon="🧭")
    st.page_link(data_export, label="Data Export", icon="📥")

    st.divider()
    st.markdown("### System")
    st.caption("D1 Customer Logbook")
    st.caption("Development version 0.1.0")
    st.caption("Internal sales management")


pg.run()
