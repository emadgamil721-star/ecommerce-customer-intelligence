
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# -----------------------------
# 1. Dashboard Configuration
# -----------------------------
st.set_page_config(
    page_title="E-Commerce Customer Intelligence",
    page_icon="📊",
    layout="wide"
)

BASE_DIR = Path(__file__).parent

st.title("📊 E-Commerce Customer Intelligence")
st.caption("Customer Analytics | RFM Segmentation | Business Intelligence")

# -----------------------------
# 2. Load Data
# -----------------------------
@st.cache_data
def load_data():
    orders = pd.read_csv(BASE_DIR / "ecommerce_orders.csv")
    customers = pd.read_csv(BASE_DIR / "customer_analysis.csv")
    rfm = pd.read_csv(BASE_DIR / "customer_rfm.csv")
    segments = pd.read_csv(BASE_DIR / "customer_business_report.csv")

    for df in [orders, customers, rfm]:
        if "Customer_ID" in df.columns:
            df["Customer_ID"] = df["Customer_ID"].astype(str)

    if "Order_Date" in orders.columns:
        orders["Order_Date"] = pd.to_datetime(
            orders["Order_Date"], errors="coerce"
        )

    return orders, customers, rfm, segments


try:
    orders, customers, rfm, segments = load_data()
except Exception as e:
    st.error(f"Data loading error: {e}")
    st.stop()

# -----------------------------
# 3. Prepare Data
# -----------------------------
if "Order_Status" in orders.columns:
    completed = orders[
        orders["Order_Status"].astype(str).str.lower() == "completed"
    ].copy()
else:
    completed = orders.copy()

if "Revenue" not in completed.columns:
    if "Quantity" in completed.columns and "Unit_Price" in completed.columns:
        completed["Revenue"] = (
            completed["Quantity"] * completed["Unit_Price"]
        )
    elif "Quantity" in completed.columns and "Price" in completed.columns:
        completed["Revenue"] = (
            completed["Quantity"] * completed["Price"]
        )

# -----------------------------
# 4. Sidebar Filters
# -----------------------------
st.sidebar.header("🔎 Dashboard Filters")

filtered = completed.copy()

if "Region" in filtered.columns:
    regions = sorted(filtered["Region"].dropna().unique())
    selected_regions = st.sidebar.multiselect(
        "Select Region",
        regions,
        default=regions
    )
    filtered = filtered[filtered["Region"].isin(selected_regions)]

if "Product" in filtered.columns:
    products = sorted(filtered["Product"].dropna().unique())
    selected_products = st.sidebar.multiselect(
        "Select Product",
        products,
        default=products
    )
    filtered = filtered[filtered["Product"].isin(selected_products)]

if "Order_Date" in filtered.columns:
    dates = filtered["Order_Date"].dropna()

    if not dates.empty:
        date_range = st.sidebar.date_input(
            "Order Date Range",
            value=(dates.min().date(), dates.max().date())
        )

        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_date, end_date = date_range
            filtered = filtered[
                filtered["Order_Date"].dt.date.between(
                    start_date, end_date
                )
            ]

# -----------------------------
# 5. KPI Metrics
# -----------------------------
total_revenue = (
    filtered["Revenue"].sum()
    if "Revenue" in filtered.columns else 0
)

total_orders = len(filtered)

unique_customers = (
    filtered["Customer_ID"].nunique()
    if "Customer_ID" in filtered.columns else 0
)

average_order_value = (
    total_revenue / total_orders if total_orders else 0
)

st.subheader("📌 Business Performance")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Revenue", f"{total_revenue:,.0f}")
c2.metric("Completed Orders", f"{total_orders:,}")
c3.metric("Customers", f"{unique_customers:,}")
c4.metric("Average Order Value", f"{average_order_value:,.0f}")

st.divider()

# -----------------------------
# 6. Revenue Analysis
# -----------------------------
st.subheader("💰 Revenue Analysis")

col1, col2 = st.columns(2)

with col1:
    if "Region" in filtered.columns and "Revenue" in filtered.columns:
        region_revenue = (
            filtered.groupby("Region", as_index=False)["Revenue"]
            .sum()
            .sort_values("Revenue", ascending=False)
        )

        fig_region = px.bar(
            region_revenue,
            x="Region",
            y="Revenue",
            title="Revenue by Region",
            text_auto=".2s"
        )
        st.plotly_chart(fig_region, use_container_width=True)

with col2:
    if "Product" in filtered.columns and "Revenue" in filtered.columns:
        product_revenue = (
            filtered.groupby("Product", as_index=False)["Revenue"]
            .sum()
            .sort_values("Revenue", ascending=False)
        )

        fig_product = px.pie(
            product_revenue,
            names="Product",
            values="Revenue",
            title="Revenue Share by Product"
        )
        st.plotly_chart(fig_product, use_container_width=True)

# -----------------------------
# 7. Customer Segmentation
# -----------------------------
st.divider()
st.subheader("👥 Customer Segmentation")

if "Segment_Name" in segments.columns:
    segment_data = segments.copy()

    if "Customers" in segment_data.columns:
        fig_segments = px.bar(
            segment_data,
            x="Segment_Name",
            y="Customers",
            color="Segment_Name",
            title="Customers by Segment",
            text_auto=True
        )
        st.plotly_chart(fig_segments, use_container_width=True)

    if "Total_Revenue" in segment_data.columns:
        fig_segment_revenue = px.bar(
            segment_data,
            x="Segment_Name",
            y="Total_Revenue",
            color="Segment_Name",
            title="Revenue Contribution by Segment",
            text_auto=".2s"
        )
        st.plotly_chart(
            fig_segment_revenue,
            use_container_width=True
        )

    st.dataframe(segment_data, use_container_width=True)
else:
    st.warning("Segment_Name column was not found in the segment report.")

# -----------------------------
# 8. Top Customers
# -----------------------------
st.divider()
st.subheader("🏆 Top 10 Customers")

if "Total_Spending" in customers.columns:
    top_customers = customers.nlargest(10, "Total_Spending")

    fig_top = px.bar(
        top_customers.sort_values("Total_Spending"),
        x="Total_Spending",
        y="Customer_ID",
        orientation="h",
        title="Top 10 Customers by Spending",
        text_auto=".2s"
    )

    st.plotly_chart(fig_top, use_container_width=True)

# -----------------------------
# 9. RFM Analysis
# -----------------------------
st.divider()
st.subheader("🎯 RFM Customer Analysis")

if all(c in rfm.columns for c in ["Recency", "Frequency", "Monetary"]):

    rfm_view = rfm.copy()

    if "Segment_Name" in rfm_view.columns:
        segment_options = sorted(
            rfm_view["Segment_Name"].dropna().unique()
        )
        selected_segments = st.multiselect(
            "Filter Customer Segments",
            segment_options,
            default=segment_options
        )
        rfm_view = rfm_view[
            rfm_view["Segment_Name"].isin(selected_segments)
        ]

    if not rfm_view.empty:
        fig_rfm = px.scatter(
            rfm_view,
            x="Recency",
            y="Monetary",
            size="Frequency",
            color="Segment_Name" if "Segment_Name" in rfm_view.columns else None,
            hover_name="Customer_ID" if "Customer_ID" in rfm_view.columns else None,
            title="Customer Recency vs Monetary Value",
            size_max=35
        )

        st.plotly_chart(fig_rfm, use_container_width=True)

    st.dataframe(rfm_view, use_container_width=True)

else:
    st.warning("RFM columns are missing. Check the customer_rfm.csv file.")

# -----------------------------
# 10. Raw Data
# -----------------------------
with st.expander("📁 View Filtered Orders Data"):
    st.dataframe(filtered, use_container_width=True)

st.caption(
    "E-Commerce Customer Intelligence | Training Dataset | Version 1.0"
)
