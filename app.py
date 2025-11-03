# app.py — Enhanced E-Commerce Dashboard
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine
from datetime import datetime

# --- Page config ---
st.set_page_config(page_title="E-Commerce Sales Dashboard", layout="wide")

# --- DB path (relative to dashboard/) ---
DB_PATH = "../data/superstore.db"

st.title("📊 E-Commerce Sales Dashboard")
st.caption("Demo: Sample Superstore dataset — interactive dashboard")

# --- Load data with caching ---
@st.cache_data(ttl=600)
def load_data(db_path=DB_PATH):
    engine = create_engine(f"sqlite:///{db_path}")
    # try reading table
    df = pd.read_sql("SELECT * FROM orders", con=engine)
    return df

# Try loading, show friendly error if anything goes wrong
try:
    df = load_data()
except Exception as e:
    st.error("Could not load data from the SQLite database.")
    st.write("Check that the DB file exists at:", DB_PATH)
    st.exception(e)
    st.stop()

# --- Basic cleaning & datetime parsing ---
# Inspect columns and normalize column names for safety
df.columns = df.columns.str.strip().str.replace(" ", "_")
# parse date column if exists
date_cols = [c for c in df.columns if "date" in c.lower()]
if date_cols:
    # choose the first date-like column
    date_col = date_cols[0]
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
else:
    date_col = None

# --- Sidebar filters ---
st.sidebar.header("Filters")
regions = sorted(df["Region"].dropna().unique()) if "Region" in df.columns else []
categories = sorted(df["Category"].dropna().unique()) if "Category" in df.columns else []

selected_regions = st.sidebar.multiselect("Region", options=regions, default=regions)
selected_categories = st.sidebar.multiselect("Category", options=categories, default=categories)

# Date range selector
if date_col is not None:
    min_date = df[date_col].min()
    max_date = df[date_col].max()
    start_date, end_date = st.sidebar.date_input("Order date range", value=(min_date.date(), max_date.date()))
else:
    start_date, end_date = None, None

# Apply filters
filtered = df.copy()
if regions:
    filtered = filtered[filtered["Region"].isin(selected_regions)]
if categories:
    filtered = filtered[filtered["Category"].isin(selected_categories)]
if date_col is not None:
    # convert to timestamps for comparison
    start_ts = pd.to_datetime(start_date)
    end_ts = pd.to_datetime(end_date)
    filtered = filtered[(filtered[date_col] >= start_ts) & (filtered[date_col] <= end_ts)]

# --- KPIs ---
total_sales = filtered["Sales"].sum() if "Sales" in filtered.columns else 0
total_profit = filtered["Profit"].sum() if "Profit" in filtered.columns else 0
total_orders = filtered["Order_ID"].nunique() if "Order_ID" in filtered.columns else len(filtered)
avg_order_value = total_sales / total_orders if total_orders > 0 else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Sales", f"${total_sales:,.2f}")
k2.metric("Total Profit", f"${total_profit:,.2f}")
k3.metric("Total Orders", f"{total_orders:,}")
k4.metric("Avg Order Value", f"${avg_order_value:,.2f}")

st.markdown("---")

# --- Charts layout ---
left_col, right_col = st.columns([2, 1])

with left_col:
    # Sales by Category
    if "Category" in filtered.columns and "Sales" in filtered.columns:
        sales_by_cat = filtered.groupby("Category", as_index=False)["Sales"].sum().sort_values("Sales", ascending=False)
        fig_cat = px.bar(sales_by_cat, x="Category", y="Sales", title="Sales by Category", hover_data=["Sales"])
        st.plotly_chart(fig_cat, use_container_width=True)
    else:
        st.warning("Columns 'Category' or 'Sales' not found for Sales by Category chart.")

    # Sales trend over time
    if date_col is not None and "Sales" in filtered.columns:
        ts = filtered.groupby(pd.Grouper(key=date_col, freq="M"))["Sales"].sum().reset_index()
        fig_ts = px.line(ts, x=date_col, y="Sales", title="Monthly Sales Trend", markers=True)
        st.plotly_chart(fig_ts, use_container_width=True)
    else:
        st.info("No date column parsed; monthly trend not available.")

with right_col:
    # Profit by Sub-Category
    if "Sub_Category" in filtered.columns and "Profit" in filtered.columns:
        profit_sub = filtered.groupby("Sub_Category", as_index=False)["Profit"].sum().sort_values("Profit", ascending=False)
        fig_profit = px.bar(profit_sub, x="Sub_Category", y="Profit", title="Profit by Sub-Category")
        st.plotly_chart(fig_profit, use_container_width=True)
    else:
        st.warning("Columns 'Sub_Category' or 'Profit' not found for Profit chart.")

# --- Data table (collapsible) ---
with st.expander("Show data sample"):
    st.dataframe(filtered.head(200))

# --- Footer / tips ---
st.markdown("---")
st.caption("Built with Streamlit • Use filters on the left to explore the data.")
