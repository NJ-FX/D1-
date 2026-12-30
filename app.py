import streamlit as st


st.set_page_config(
    page_title="D1 | Customer Logbook",
    page_icon=":material/dashboard:",
    layout="wide",
    initial_sidebar_state="expanded",
)


dashboard = st.Page(
    "pages/1_Dashboard.py",
    title="Dashboard",
    icon=":material/dashboard:",
    default=True,
)
customers = st.Page(
    "pages/2_Customers.py",
    title="Customers",
    icon=":material/group:",
)
sales = st.Page(
    "pages/3_Sales_Pipeline.py",
    title="Sales Pipeline",
    icon=":material/filter_alt:",
)
activities = st.Page(
    "pages/4_Activities.py",
    title="Activities",
    icon=":material/history:",
)
analytics = st.Page(
    "pages/5_Analytics.py",
    title="Analytics",
    icon=":material/monitoring:",
)
sales_assistant = st.Page(
    "pages/6_Sales_Assistant.py",
    title="Sales Assistant",
    icon=":material/assistant_direction:",
)
data_export = st.Page(
    "pages/7_Data_Export.py",
    title="Data Export",
    icon=":material/download:",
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
    with st.container(horizontal=True, vertical_alignment="center"):
        st.title("D1", width="content", anchor=False)
        st.caption("**D A R K L I Q U I D I T Y**")
    st.divider(gap="small")
    st.caption(":green[CUSTOMER LOGBOOK]")
    for page in (dashboard, customers, sales, activities):
        st.page_link(page, width="stretch")

    st.space("small")
    st.caption("TOOLS")
    for page in (analytics, sales_assistant, data_export):
        st.page_link(page, width="stretch")


pg.run()
