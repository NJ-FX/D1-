
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "customer_logbook.csv"

st.set_page_config(
    page_title="D1 | Customer Logbook",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# 2. DESIGN SYSTEM
# ============================================================

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background-color: #0b0e13;
        color: #e8edf5;
    }

    [data-testid="stSidebar"] {
        background-color: #10151d;
        border-right: 1px solid #222b38;
    }

    [data-testid="stSidebar"] * {
        color: #dce3ed;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    h1, h2, h3 {
        color: #f1f5fb !important;
        font-weight: 700 !important;
    }

    .d1-brand {
        font-size: 28px;
        font-weight: 800;
        letter-spacing: 3px;
        color: #ffffff;
    }

    .d1-subtitle {
        color: #8592a5;
        font-size: 12px;
        letter-spacing: 2px;
        margin-top: -5px;
    }

    .section-label {
        color: #8492a6;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 12px;
    }

    div[data-testid="stMetric"] {
        background: #121923;
        border: 1px solid #263243;
        border-radius: 12px;
        padding: 18px;
    }

    div[data-testid="stMetricLabel"] {
        color: #94a3b8;
    }

    div[data-testid="stMetricValue"] {
        color: #f1f5fb;
        font-weight: 700;
    }

    div[data-testid="stMetricDelta"] {
        font-size: 12px;
    }

    .dashboard-card {
        background: #121923;
        border: 1px solid #263243;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 15px;
    }

    .status-text {
        color: #94a3b8;
        font-size: 13px;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #263243;
        border-radius: 10px;
    }

    .stButton button {
        border-radius: 8px;
        font-weight: 600;
    }

    hr {
        border-color: #263243;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# 3. DATA MANAGEMENT
# ============================================================

@st.cache_data
def load_customers():
    if not DATA_FILE.exists():
        return pd.DataFrame()

    df = pd.read_csv(DATA_FILE)

    if "date_added" in df.columns:
        df["date_added"] = pd.to_datetime(
            df["date_added"], errors="coerce"
        )

    if "acquisition_date" in df.columns:
        df["acquisition_date"] = pd.to_datetime(
            df["acquisition_date"], errors="coerce"
        )

    if "revenue" in df.columns:
        df["revenue"] = pd.to_numeric(
            df["revenue"], errors="coerce"
        ).fillna(0)

    return df


customers = load_customers()


# ============================================================
# 4. SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        '<div class="d1-brand">D1</div>'
        '<div class="d1-subtitle">CUSTOMER INTELLIGENCE</div>',
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### Navigation")

    st.page_link("app.py", label="Dashboard", icon="📊")

    st.page_link(
        "pages/2_Customers.py",
        label="Customers",
        icon="👥"
    )

    st.page_link(
        "pages/3_Sales_Pipeline.py",
        label="Sales Pipeline",
        icon="🎯"
    )

    st.page_link(
        "pages/4_Activities.py",
        label="Activities",
        icon="📅"
    )

    st.page_link(
        "pages/5_Analytics.py",
        label="Analytics",
        icon="📈"
    )

    st.page_link(
        "pages/6_AI_Assistant.py",
        label="AI Assistant",
        icon="🤖"
    )

    st.divider()

    st.markdown("### System")

    st.caption("D1 Customer Logbook")
    st.caption("Development version 0.1.0")
    st.caption("Internal sales management")


# ============================================================
# 5. DASHBOARD HEADER
# ============================================================

st.markdown(
    '<div class="section-label">D1 / INTERNAL MANAGEMENT</div>',
    unsafe_allow_html=True
)

st.title("Dashboard")

st.markdown(
    '<p class="status-text">'
    'Customer acquisition, sales performance and client intelligence.'
    '</p>',
    unsafe_allow_html=True
)

st.divider()


# ============================================================
# 6. KEY PERFORMANCE INDICATORS
# ============================================================

total_customers = len(customers)

if "status" in customers.columns:
    closed_customers = customers[
        customers["status"].astype(str).str.lower().isin(
            ["closed client", "customer", "active client"]
        )
    ]
else:
    closed_customers = pd.DataFrame()

closed_count = len(closed_customers)

total_revenue = (
    closed_customers["revenue"].sum()
    if "revenue" in closed_customers.columns
    else 0
)

average_revenue = (
    total_revenue / closed_count
    if closed_count > 0
    else 0
)

conversion_rate = (
    closed_count / total_customers * 100
    if total_customers > 0
    else 0
)

st.markdown(
    '<div class="section-label">PERFORMANCE OVERVIEW</div>',
    unsafe_allow_html=True
)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Customers", total_customers)
col2.metric("Closed Clients", closed_count)
col3.metric("Recorded Revenue", f"€{total_revenue:,.2f}")
col4.metric("Average Client Revenue", f"€{average_revenue:,.2f}")

st.caption(
    f"Recorded conversion: {conversion_rate:.1f}% "
    "(closed clients / all recorded contacts)."
)

st.divider()


# ============================================================
# 7. SALES PIPELINE
# ============================================================

left, right = st.columns([1.5, 1])

with left:

    st.markdown("### Customer Overview")

    if not customers.empty:

        display_columns = [
            column for column in [
                "customer_name",
                "company",
                "status",
                "plan",
                "revenue",
                "date_added"
            ]
            if column in customers.columns
        ]

        display_df = customers[display_columns].copy()

        display_df = display_df.rename(columns={
            "customer_name": "Customer",
            "company": "Company",
            "status": "Status",
            "plan": "Subscription",
            "revenue": "Revenue",
            "date_added": "Date Added"
        })

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No customer records found yet.")

with right:

    st.markdown("### Sales Pipeline")

    if not customers.empty and "status" in customers.columns:

        pipeline = (
            customers["status"]
            .fillna("Unassigned")
            .value_counts()
            .reset_index()
        )

        pipeline.columns = ["Status", "Customers"]

        fig = px.pie(
            pipeline,
            names="Status",
            values="Customers",
            hole=0.68,
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#dce3ed",
            margin=dict(t=15, b=15, l=15, r=15),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.2
            )
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:
        st.info("Pipeline data will appear here.")

st.divider()


# ============================================================
# 8. SYSTEM FOOTER
# ============================================================

st.markdown(
    '<p class="status-text">'
    'D1 CUSTOMER LOGBOOK · INTERNAL MANAGEMENT SYSTEM'
    '</p>',
    unsafe_allow_html=True
)
