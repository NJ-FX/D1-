from database.connection import init_db
from services.customer_service import get_customers
from services.reporting import ContactSummary, contact_frame
import plotly.express as px
import streamlit as st


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================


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
        background-color: #0A0A0A;
        color: #E8E8E8;
    }

    [data-testid="stSidebar"] {
        background-color: #111111;
        border-right: 1px solid #292929;
    }

    [data-testid="stSidebar"] * {
        color: #E0E0E0;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    h1, h2, h3 {
        color: #F1F1F1 !important;
        font-weight: 700 !important;
    }

    .d1-brand {
        font-size: 28px;
        font-weight: 800;
        letter-spacing: 3px;
        color: #ffffff;
    }

    .d1-subtitle {
        color: #A0A0A0;
        font-size: 12px;
        letter-spacing: 2px;
        margin-top: -5px;
    }

    .section-label {
        color: #A0A0A0;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 12px;
    }

    div[data-testid="stMetric"] {
        background: #151515;
        border: 1px solid #303030;
        border-radius: 6px;
        padding: 18px;
    }

    div[data-testid="stMetricLabel"] {
        color: #A0A0A0;
    }

    div[data-testid="stMetricValue"] {
        color: #F1F1F1;
        font-weight: 700;
    }

    div[data-testid="stMetricDelta"] {
        font-size: 12px;
    }

    .dashboard-card {
        background: #151515;
        border: 1px solid #303030;
        border-radius: 6px;
        padding: 20px;
        margin-bottom: 15px;
    }

    .status-text {
        color: #A0A0A0;
        font-size: 13px;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #303030;
        border-radius: 10px;
    }

    .stButton button {
        border-radius: 8px;
        font-weight: 600;
    }

    hr {
        border-color: #303030;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# 3. DATA MANAGEMENT
# ============================================================

init_db()

customers = contact_frame(
    get_customers(), "customer_name", "company", "plan", "date_added"
)

# ============================================================
# 4. SIDEBAR
# ============================================================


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

summary = ContactSummary(customers)

st.markdown(
    '<div class="section-label">PERFORMANCE OVERVIEW</div>',
    unsafe_allow_html=True
)

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Total Contacts", summary.total_contacts)
col2.metric("Open Prospects", summary.open_prospects)
col3.metric("Converted Customers", summary.converted_customers)
col4.metric("Recorded Customer Revenue", f"€{summary.customer_revenue:,.2f}")
col5.metric("Average Customer Revenue", f"€{summary.average_revenue:,.2f}")

st.caption(
    f"Conversion Rate: {summary.conversion_rate:.1f}% "
    "(converted customers / total contacts)."
)

st.divider()


# ============================================================
# 7. SALES PIPELINE
# ============================================================

left, right = st.columns([1.5, 1])

with left:

    st.markdown("### Contact Overview")

    if not customers.empty:

        display_df = customers[[
            "customer_name", "company", "status", "plan", "revenue", "date_added"
        ]].rename(columns={
            "customer_name": "Contact",
            "company": "Company",
            "status": "Status",
            "plan": "Subscription",
            "revenue": "Revenue",
            "date_added": "Date Added"
        })

        st.dataframe(
            display_df,
            alt="Contacts with current stage, subscription, revenue and date added",
            hide_index=True
        )

    else:
        st.info("No customer records found yet.")

with right:

    st.markdown("### Sales Pipeline")

    if not customers.empty:

        pipeline = summary.stage_data()
        fig = px.pie(
            pipeline[pipeline["Contacts"] > 0],
            names="Stage",
            values="Contacts",
            hole=0.68,
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#E0E0E0",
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
            alt="Share of total contacts in each sales stage",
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

from database.connection import init_db

init_db()