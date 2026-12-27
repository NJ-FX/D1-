import pandas as pd
import plotly.express as px
import streamlit as st

from database.connection import init_db
from services import customer_service


st.set_page_config(
    page_title="Analytics | D1",
    page_icon="📈",
    layout="wide",
)

init_db()


st.markdown(
    """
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

    .section-label {
        color: #8492a6;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
    }

    .analytics-note {
        color: #8492a6;
        font-size: 0.9rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown(
    '<div class="section-label">D1 / SALES INTELLIGENCE</div>',
    unsafe_allow_html=True,
)
st.title("Analytics")
st.caption("Review customer acquisition, pipeline mix, revenue, and follow-ups.")


customers = customer_service.get_customers()

if not customers:
    st.info("Add customer records to begin building analytics.")
    st.stop()


records = [
    {
        "customer_name": customer.customer_name,
        "status": customer.status,
        "acquisition_source": customer.acquisition_source,
        "revenue": customer.revenue,
        "date_added": customer.date_added,
        "next_follow_up": customer.next_follow_up,
    }
    for customer in customers
]

df = pd.DataFrame(records)

df["status"] = (
    df["status"]
    .fillna("Unknown")
    .astype(str)
    .str.strip()
    .replace("", "Unknown")
)

df["acquisition_source"] = (
    df["acquisition_source"]
    .fillna("Unspecified")
    .astype(str)
    .str.strip()
    .replace("", "Unspecified")
)

df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce").fillna(0)

df["date_added"] = pd.to_datetime(
    df["date_added"],
    utc=True,
    errors="coerce",
)

df["next_follow_up"] = pd.to_datetime(
    df["next_follow_up"],
    utc=True,
    errors="coerce",
)


st.divider()

period = st.selectbox(
    "Reporting period",
    ["All time", "Last 30 days", "Last 90 days", "Year to date"],
)

today = pd.Timestamp.now(tz="UTC").normalize()

if period == "Last 30 days":
    start_date = today - pd.Timedelta(days=29)
elif period == "Last 90 days":
    start_date = today - pd.Timedelta(days=89)
elif period == "Year to date":
    start_date = pd.Timestamp(
        year=today.year,
        month=1,
        day=1,
        tz="UTC",
    )
else:
    start_date = None

if start_date is None:
    report_df = df.copy()
else:
    report_df = df[
        df["date_added"].notna()
        & (df["date_added"] >= start_date)
    ].copy()


total_contacts = len(report_df)
open_stages = ["New Lead", "Contacted", "Qualified", "Trial"]

open_prospects = int(report_df["status"].isin(open_stages).sum())
converted_customers = int(report_df["status"].eq("Customer").sum())

conversion_rate = (
    converted_customers / total_contacts * 100
    if total_contacts
    else 0
)

customer_revenue = float(
    report_df.loc[
        report_df["status"].eq("Customer"),
        "revenue",
    ].sum()
)


st.markdown(
    '<div class="section-label">PERIOD SUMMARY</div>',
    unsafe_allow_html=True,
)

metric1, metric2, metric3, metric4 = st.columns(4)

metric1.metric("Contacts", total_contacts)
metric2.metric("Open Prospects", open_prospects)
metric3.metric("Customers", converted_customers)
metric4.metric("Recorded Customer Revenue", f"€{customer_revenue:,.2f}")

st.caption(
    "Conversion rate uses each contact’s current status. "
    "The database does not store historical stage changes."
)


st.divider()

left, right = st.columns(2)

with left:
    st.subheader("Pipeline by Stage")

    stage_order = [
        "New Lead",
        "Contacted",
        "Qualified",
        "Trial",
        "Customer",
        "Lost",
    ]

    extra_stages = sorted(
        set(report_df["status"]) - set(stage_order)
    )
    stage_order.extend(extra_stages)

    stage_counts = report_df["status"].value_counts()

    stage_data = pd.DataFrame(
        {
            "Stage": stage_order,
            "Contacts": [
                int(stage_counts.get(stage, 0))
                for stage in stage_order
            ],
        }
    )

    stage_chart = px.bar(
        stage_data,
        x="Contacts",
        y="Stage",
        orientation="h",
        text="Contacts",
        color_discrete_sequence=["#5b91e5"],
    )

    stage_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
    )

    stage_chart.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce3ed",
        margin=dict(t=20, b=20, l=20, r=30),
        yaxis={
            "categoryorder": "array",
            "categoryarray": list(reversed(stage_order)),
        },
    )

    stage_chart.update_xaxes(
        gridcolor="#263243",
        zerolinecolor="#263243",
    )
    stage_chart.update_yaxes(
        gridcolor="#263243",
        zerolinecolor="#263243",
    )

    st.plotly_chart(
        stage_chart,
        width="stretch",
        config={"displayModeBar": False},
    )


with right:
    st.subheader("Contacts by Acquisition Source")

    source_data = (
        report_df["acquisition_source"]
        .value_counts()
        .rename_axis("Source")
        .reset_index(name="Contacts")
    )

    source_chart = px.bar(
        source_data,
        x="Contacts",
        y="Source",
        orientation="h",
        text="Contacts",
        color_discrete_sequence=["#39a98a"],
    )

    source_chart.update_traces(
        textposition="outside",
        cliponaxis=False,
    )

    source_chart.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce3ed",
        margin=dict(t=20, b=20, l=20, r=30),
        yaxis={"categoryorder": "total ascending"},
    )

    source_chart.update_xaxes(
        gridcolor="#263243",
        zerolinecolor="#263243",
    )
    source_chart.update_yaxes(
        gridcolor="#263243",
        zerolinecolor="#263243",
    )

    st.plotly_chart(
        source_chart,
        width="stretch",
        config={"displayModeBar": False},
    )


st.divider()
st.subheader("Contacts Added Over Time")

dated_contacts = report_df.dropna(subset=["date_added"]).copy()

if dated_contacts.empty:
    st.info("There are no dated contacts in this reporting period.")
else:
    monthly_data = (
        dated_contacts
        .set_index("date_added")
        .resample("MS")
        .size()
        .rename("Contacts Added")
        .reset_index()
    )

    monthly_data["Month"] = monthly_data["date_added"].dt.strftime(
        "%b %Y"
    )

    growth_chart = px.line(
        monthly_data,
        x="Month",
        y="Contacts Added",
        markers=True,
        color_discrete_sequence=["#e5a84b"],
    )

    growth_chart.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce3ed",
        margin=dict(t=20, b=20, l=20, r=20),
    )

    growth_chart.update_xaxes(
        gridcolor="#263243",
        zerolinecolor="#263243",
    )
    growth_chart.update_yaxes(
        gridcolor="#263243",
        zerolinecolor="#263243",
        rangemode="tozero",
    )

    st.plotly_chart(
        growth_chart,
        width="stretch",
        config={"displayModeBar": False},
    )


st.divider()
st.subheader("Follow-up Workload")

follow_up_data = df[
    df["next_follow_up"].notna()
    & df["status"].ne("Lost")
    & (
        df["next_follow_up"]
        <= today + pd.Timedelta(days=30)
    )
].copy()

overdue_count = int(
    (follow_up_data["next_follow_up"] < today).sum()
)

due_soon_count = int(
    (
        (follow_up_data["next_follow_up"] >= today)
        & (
            follow_up_data["next_follow_up"]
            <= today + pd.Timedelta(days=30)
        )
    ).sum()
)

follow_up_metric1, follow_up_metric2 = st.columns(2)
follow_up_metric1.metric("Overdue", overdue_count)
follow_up_metric2.metric("Due in Next 30 Days", due_soon_count)

if follow_up_data.empty:
    st.info("There are no overdue or upcoming follow-ups.")
else:
    follow_up_data["Follow-up Date"] = (
        follow_up_data["next_follow_up"].dt.strftime("%Y-%m-%d")
    )

    follow_up_data["Days Until Due"] = (
        follow_up_data["next_follow_up"].dt.normalize() - today
    ).dt.days

    follow_up_data = follow_up_data.sort_values("next_follow_up")

    st.dataframe(
        follow_up_data[
            [
                "customer_name",
                "status",
                "Follow-up Date",
                "Days Until Due",
            ]
        ].rename(
            columns={
                "customer_name": "Customer",
                "status": "Stage",
            }
        ),
        width="stretch",
        hide_index=True,
    )


st.caption(
    "Analytics use current customer records and recorded revenue only. "
    "No forecasted sales are included."
)

st.divider()
st.caption("D1 CUSTOMER LOGBOOK · ANALYTICS")