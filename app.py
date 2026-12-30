import streamlit as st
from database.connection import init_db


st.set_page_config(
    page_title="D1 | Customer Logbook",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)


dashboard = st.Page(
    "pages/1_Dashboard.py",
    title="Dashboard",
    default=True,
)
customers = st.Page(
    "pages/2_Customers.py",
    title="Customers",
)
sales = st.Page(
    "pages/3_Sales_Pipeline.py",
    title="Sales Pipeline",
)
activities = st.Page(
    "pages/4_Activities.py",
    title="Activities",
)
analytics = st.Page(
    "pages/5_Analytics.py",
    title="Analytics",
)
sales_assistant = st.Page(
    "pages/6_Sales_Assistant.py",
    title="Sales Assistant",
)
data_export = st.Page(
    "pages/7_Data_Export.py",
    title="Data Export",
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
    position="top",
)


st.markdown("""
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {
    display: none;
}
.stApp .block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}
.stApp h1 { font-size: 22px !important; line-height: 1.3; }
.stApp h2 { font-size: 16px !important; line-height: 1.4; }
.stApp h3 { font-size: 14px !important; line-height: 1.4; }
.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stWidgetLabel"] p { font-size: 13px; }
.stApp [data-testid="stMetric"] {
    background: #111111;
    border: 1px solid #292929;
    border-radius: 4px;
    padding: 10px 12px;
}
.stApp [data-testid="stMetricLabel"] p { font-size: 11px; }
.stApp [data-testid="stMetricValue"] { font-size: 20px; line-height: 1.3; }
.stApp [data-testid="stMetricDelta"] { font-size: 11px; }
.stApp [data-testid="stVerticalBlock"] { gap: 0.65rem; }
.stApp button[kind="primary"], .stApp button[kind="secondary"] {
    background: #111111;
    color: #9AC9A4;
    border: 1px solid #526B57;
    border-radius: 4px;
    font-size: 13px;
}
.stApp button[kind="primary"]:hover, .stApp button[kind="secondary"]:hover {
    background: #202B22;
    color: #E8E8E8;
}
</style>
""", unsafe_allow_html=True)

init_db()
pg.run()
