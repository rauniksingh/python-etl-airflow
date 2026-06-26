import pandas as pd
import requests
import streamlit as st

API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="Sales Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container { padding-top: 1.5rem; }
        .hero {
            background: linear-gradient(120deg, #0f172a 0%, #1e3a5f 45%, #0ea5e9 100%);
            border-radius: 16px;
            padding: 1.75rem 2rem;
            margin-bottom: 1.5rem;
            color: white;
        }
        .hero h1 { margin: 0; font-size: 2rem; font-weight: 700; }
        .hero p { margin: 0.5rem 0 0; opacity: 0.9; }
        div[data-testid="stMetric"] {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 0.75rem 1rem;
        }
        .insight-box {
            background: #eff6ff;
            border-left: 4px solid #2563eb;
            padding: 0.85rem 1rem;
            border-radius: 8px;
            margin-top: 0.5rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def api_get(path: str, params: dict | None = None):
    response = requests.get(f"{API_BASE}{path}", params=params or {}, timeout=30)
    response.raise_for_status()
    return response.json()


def fmt_currency(value: float) -> str:
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.2f}B"
    if value >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"${value / 1_000:.1f}K"
    return f"${value:,.0f}"


def build_params(product: str | None, start, end) -> dict:
    params = {}
    if product and product != "All products":
        params["product"] = product
    if start:
        params["start_date"] = start.isoformat()
    if end:
        params["end_date"] = end.isoformat()
    return params


try:
    date_bounds = api_get("/meta/date-range")
except requests.RequestException:
    st.error("Cannot reach the analytics API. Start it with: `uvicorn api.main:app --reload`")
    st.stop()

st.markdown(
    """
    <div class="hero">
        <h1>Sales Analytics Command Center</h1>
        <p>Live insights from PostgreSQL — revenue, product mix, trends, and customer behavior.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Filters")
    product = st.selectbox(
        "Product",
        ["All products", "Laptop", "Phone", "Tablet"],
    )
    start_date = st.date_input(
        "Start date",
        value=pd.to_datetime(date_bounds["min_date"]).date(),
        min_value=pd.to_datetime(date_bounds["min_date"]).date(),
        max_value=pd.to_datetime(date_bounds["max_date"]).date(),
    )
    end_date = st.date_input(
        "End date",
        value=pd.to_datetime(date_bounds["max_date"]).date(),
        min_value=pd.to_datetime(date_bounds["min_date"]).date(),
        max_value=pd.to_datetime(date_bounds["max_date"]).date(),
    )
    if start_date > end_date:
        st.warning("Start date must be before end date.")
        st.stop()
    st.divider()
    st.caption("Suggested analytics")
    st.markdown(
        """
        - **Revenue & AOV** — headline health metrics
        - **Daily trend** — spot spikes and seasonality
        - **Product mix** — where revenue comes from
        - **Order buckets** — ticket-size distribution
        - **Top customers** — high-value segments
        """
    )

params = build_params(product, start_date, end_date)

metrics = api_get("/metrics", params)
by_product = api_get("/analytics/by-product", params)
daily = api_get("/analytics/daily-trend", params)
monthly = api_get("/analytics/monthly-trend", params)
top_customers = api_get("/analytics/top-customers", {**params, "limit": 15})
distribution = api_get("/analytics/order-distribution", params)

product_df = pd.DataFrame(by_product)
daily_df = pd.DataFrame(daily)
monthly_df = pd.DataFrame(monthly)
customers_df = pd.DataFrame(top_customers)
distribution_df = pd.DataFrame(distribution)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Revenue", fmt_currency(metrics["total_revenue"]))
c2.metric("Orders", f"{metrics['total_orders']:,}")
c3.metric("Avg Order Value", fmt_currency(metrics["avg_order_value"]))
c4.metric("Unique Customers", f"{metrics['unique_customers']:,}")

if not product_df.empty:
    top = product_df.iloc[0]
    share = top["revenue"] / product_df["revenue"].sum() * 100
    st.markdown(
        f"""
        <div class="insight-box">
            <strong>Insight:</strong> <em>{top['product']}</em> leads with
            {fmt_currency(top['revenue'])} ({share:.1f}% of filtered revenue).
            Peak single order in range: {fmt_currency(metrics['max_order_value'])}.
        </div>
        """,
        unsafe_allow_html=True,
    )

tab_overview, tab_products, tab_trends, tab_customers = st.tabs(
    ["Overview", "Products", "Trends", "Customers"]
)

with tab_overview:
    left, right = st.columns([1.4, 1])
    with left:
        st.subheader("Daily Revenue Trend")
        if daily_df.empty:
            st.info("No data for the selected filters.")
        else:
            chart_df = daily_df.set_index("day")[["revenue"]]
            st.line_chart(chart_df, color="#2563eb")
            st.caption("Use this to detect growth, dips, or unusual daily spikes.")
    with right:
        st.subheader("Order Value Mix")
        if distribution_df.empty:
            st.info("No distribution data available.")
        else:
            dist_chart = distribution_df.set_index("bucket")[["orders"]]
            st.bar_chart(dist_chart, color="#7c3aed")
            st.caption("Shows whether sales skew toward small or large tickets.")

with tab_products:
    col_a, col_b = st.columns([1, 1])
    with col_a:
        st.subheader("Revenue by Product")
        if product_df.empty:
            st.info("No product data for the selected filters.")
        else:
            product_chart = product_df.set_index("product")[["revenue"]]
            st.bar_chart(product_chart, color="#059669")
    with col_b:
        st.subheader("Product Performance Table")
        if not product_df.empty:
            display = product_df.copy()
            display["revenue"] = display["revenue"].map(fmt_currency)
            display["avg_order_value"] = display["avg_order_value"].map(fmt_currency)
            display = display.rename(
                columns={
                    "product": "Product",
                    "orders": "Orders",
                    "revenue": "Revenue",
                    "avg_order_value": "AOV",
                }
            )
            st.dataframe(display, use_container_width=True, hide_index=True)

with tab_trends:
    st.subheader("Monthly Revenue & Orders")
    if monthly_df.empty:
        st.info("No monthly data for the selected filters.")
    else:
        monthly_df = monthly_df.copy()
        monthly_df["month_label"] = monthly_df["month"].apply(
            lambda m: pd.Timestamp(2025, int(m), 1).strftime("%b")
        )
        trend_cols = st.columns(2)
        with trend_cols[0]:
            st.line_chart(
                monthly_df.set_index("month_label")[["revenue"]],
                color="#0ea5e9",
            )
        with trend_cols[1]:
            st.line_chart(
                monthly_df.set_index("month_label")[["orders"]],
                color="#f97316",
            )
        st.caption("Compare revenue vs order volume to see if growth is volume- or value-driven.")

with tab_customers:
    st.subheader("Top Customers by Spend")
    if customers_df.empty:
        st.info("No customer data for the selected filters.")
    else:
        display_customers = customers_df.copy()
        display_customers["total_spend"] = display_customers["total_spend"].map(fmt_currency)
        display_customers["avg_order_value"] = display_customers["avg_order_value"].map(fmt_currency)
        display_customers = display_customers.rename(
            columns={
                "customer_id": "Customer ID",
                "orders": "Orders",
                "total_spend": "Total Spend",
                "avg_order_value": "AOV",
            }
        )
        st.dataframe(display_customers, use_container_width=True, hide_index=True)
        st.caption(
            "Identify VIP buyers for retention campaigns. "
            "High order count + high AOV = strongest loyalty signal."
        )
