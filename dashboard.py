"""
dashboard.py
------------
Streamlit Inventory Analytics Dashboard
Run:  streamlit run dashboard.py
"""

import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import streamlit as st
import os

DB_PATH = "inventory.db"

# ─────────────────────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Inventory Analytics",
    page_icon="📦",
    layout="wide",
)

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS – minimal dark-accent theme
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #1e3a5f 0%, #2d5a8e 100%);
        border-radius: 12px;
        padding: 20px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    .metric-card h2 { font-size: 2.2rem; margin: 0; font-weight: 700; }
    .metric-card p  { font-size: 0.9rem; margin: 4px 0 0; opacity: 0.85; }
    .section-title  { font-size: 1.2rem; font-weight: 600; margin: 24px 0 10px; color: #1e3a5f; }
    .low-stock-badge {
        background: #ff4b4b; color: white; padding: 2px 8px;
        border-radius: 10px; font-size: 0.75rem; font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# DB helpers
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def query(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


def check_db():
    return os.path.exists(DB_PATH)

# ─────────────────────────────────────────────────────────────────────────────
# Guard
# ─────────────────────────────────────────────────────────────────────────────
if not check_db():
    st.error("⚠️ Database not found. Please run `python create_tables.py` then `python load_data.py` first.")
    st.stop()

# ─────────────────────────────────────────────────────────────────────────────
# Load data
# ─────────────────────────────────────────────────────────────────────────────
products   = query("SELECT * FROM products")
inventory  = query("SELECT * FROM inventory")
sales      = query("SELECT * FROM sales")
suppliers  = query("SELECT * FROM suppliers")

inv_full = (
    inventory
    .merge(products, on="product_id", how="left")
    .merge(suppliers, on="supplier_id", how="left")
)
inv_full["low_stock"] = inv_full["quantity"] < inv_full["reorder_level"]

sales["sale_date"] = pd.to_datetime(sales["sale_date"])

# ─────────────────────────────────────────────────────────────────────────────
# Sidebar filters
# ─────────────────────────────────────────────────────────────────────────────
st.sidebar.image("https://img.icons8.com/fluency/96/warehouse.png", width=64)
st.sidebar.title("Filters")

categories = ["All"] + sorted(products["category"].dropna().unique().tolist())
sel_cat = st.sidebar.selectbox("Category", categories)

warehouses = ["All"] + sorted(inventory["warehouse"].dropna().unique().tolist())
sel_wh = st.sidebar.selectbox("Warehouse", warehouses)

st.sidebar.markdown("---")
date_min = sales["sale_date"].min().date()
date_max = sales["sale_date"].max().date()
date_range = st.sidebar.date_input("Sales date range", value=(date_min, date_max),
                                   min_value=date_min, max_value=date_max)

# Apply filters
inv_f = inv_full.copy()
if sel_cat != "All":
    inv_f = inv_f[inv_f["category"] == sel_cat]
if sel_wh != "All":
    inv_f = inv_f[inv_f["warehouse"] == sel_wh]

sales_f = sales.merge(products[["product_id","category"]], on="product_id", how="left")
if sel_cat != "All":
    sales_f = sales_f[sales_f["category"] == sel_cat]
if len(date_range) == 2:
    sales_f = sales_f[(sales_f["sale_date"].dt.date >= date_range[0]) &
                      (sales_f["sale_date"].dt.date <= date_range[1])]

# ─────────────────────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────────────────────
st.title("📦 Inventory Analytics Dashboard")
st.caption("Powered by Streamlit · SQLite · Pandas · Matplotlib")
st.markdown("---")

# ─────────────────────────────────────────────────────────────────────────────
# KPI cards
# ─────────────────────────────────────────────────────────────────────────────
total_products  = len(inv_f["product_id"].unique())
total_stock     = inv_f["quantity"].sum()
low_stock_count = inv_f["low_stock"].sum()
total_revenue   = sales_f["revenue"].sum()

c1, c2, c3, c4 = st.columns(4)
for col, title, value in [
    (c1, "Total Products",    f"{total_products:,}"),
    (c2, "Units in Stock",    f"{total_stock:,}"),
    (c3, "Low-Stock Alerts",  f"{int(low_stock_count)}"),
    (c4, "Total Revenue",     f"₹{total_revenue:,.0f}"),
]:
    col.markdown(f"""
    <div class="metric-card">
        <h2>{value}</h2>
        <p>{title}</p>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Chart helpers
# ─────────────────────────────────────────────────────────────────────────────
PALETTE = ["#1e3a5f","#2d5a8e","#4a90c4","#6db3e3","#a8d4f0",
           "#c8e6f7","#e8f4fd","#ff6b6b","#ffa07a","#90ee90"]

def style_ax(ax, title):
    ax.set_title(title, fontsize=12, fontweight="bold", color="#1e3a5f", pad=10)
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(labelsize=9)
    ax.set_facecolor("#f8fbff")
    return ax

# ─────────────────────────────────────────────────────────────────────────────
# Row 1 – Stock by Category | Revenue by Category
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<p class="section-title">📊 Stock & Revenue Overview</p>', unsafe_allow_html=True)
col_l, col_r = st.columns(2)

with col_l:
    stock_cat = inv_f.groupby("category")["quantity"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(6, 3.5))
    bars = ax.bar(stock_cat.index, stock_cat.values,
                  color=PALETTE[:len(stock_cat)], edgecolor="white", linewidth=0.5)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.set_xlabel("Category", fontsize=9)
    ax.set_ylabel("Units", fontsize=9)
    plt.xticks(rotation=30, ha="right")
    style_ax(ax, "Stock by Category")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close()

with col_r:
    rev_cat = sales_f.groupby("category")["revenue"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(6, 3.5))
    wedges, texts, autotexts = ax.pie(
        rev_cat.values, labels=rev_cat.index,
        colors=PALETTE[:len(rev_cat)], autopct="%1.1f%%",
        startangle=140, pctdistance=0.82,
        wedgeprops={"edgecolor": "white", "linewidth": 1.5}
    )
    for t in autotexts: t.set_fontsize(8)
    ax.set_title("Revenue by Category", fontsize=12, fontweight="bold", color="#1e3a5f", pad=10)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close()

# ─────────────────────────────────────────────────────────────────────────────
# Row 2 – Monthly Revenue Trend | Top 10 Products by Stock
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<p class="section-title">📈 Trends & Rankings</p>', unsafe_allow_html=True)
col_l2, col_r2 = st.columns(2)

with col_l2:
    monthly = (
        sales_f.groupby(sales_f["sale_date"].dt.to_period("M"))["revenue"]
        .sum().reset_index()
    )
    monthly["sale_date"] = monthly["sale_date"].astype(str)
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.plot(monthly["sale_date"], monthly["revenue"],
            color="#1e3a5f", linewidth=2.5, marker="o", markersize=5, markerfacecolor="#4a90c4")
    ax.fill_between(monthly["sale_date"], monthly["revenue"], alpha=0.12, color="#1e3a5f")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:,.0f}"))
    plt.xticks(rotation=30, ha="right", fontsize=8)
    ax.set_xlabel("Month", fontsize=9)
    ax.set_ylabel("Revenue", fontsize=9)
    style_ax(ax, "Monthly Revenue Trend")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close()

with col_r2:
    top10 = inv_f.groupby("product_name")["quantity"].sum().nlargest(10)
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.barh(top10.index[::-1], top10.values[::-1],
            color=PALETTE[:len(top10)], edgecolor="white")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    ax.set_xlabel("Units", fontsize=9)
    style_ax(ax, "Top 10 Products by Stock")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close()

# ─────────────────────────────────────────────────────────────────────────────
# Row 3 – Low Stock Alerts table
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<p class="section-title">🚨 Low Stock Alerts</p>', unsafe_allow_html=True)
low_df = inv_f[inv_f["low_stock"]][
    ["product_name","category","quantity","reorder_level","warehouse","supplier_name"]
].sort_values("quantity")

if low_df.empty:
    st.success("✅ All products are above reorder levels.")
else:
    low_df = low_df.rename(columns={
        "product_name": "Product", "category": "Category",
        "quantity": "Qty", "reorder_level": "Reorder Level",
        "warehouse": "Warehouse", "supplier_name": "Supplier"
    })
    st.dataframe(
        low_df.style
            .highlight_between(subset=["Qty"], left=0, right=0, color="#ffe0e0")
            .format({"Qty": "{:,}", "Reorder Level": "{:,}"}),
        use_container_width=True, height=240
    )

# ─────────────────────────────────────────────────────────────────────────────
# Row 4 – Supplier Performance | Warehouse Distribution
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<p class="section-title">🏭 Supplier & Warehouse Insights</p>', unsafe_allow_html=True)
col_s, col_w = st.columns(2)

with col_s:
    sup_perf = (
        inv_f.groupby("supplier_name")["quantity"].sum()
        .sort_values(ascending=False).head(8)
    )
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.bar(sup_perf.index, sup_perf.values,
           color=PALETTE[:len(sup_perf)], edgecolor="white")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))
    plt.xticks(rotation=30, ha="right", fontsize=8)
    ax.set_xlabel("Supplier", fontsize=9)
    ax.set_ylabel("Units Supplied", fontsize=9)
    style_ax(ax, "Units by Supplier")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close()

with col_w:
    wh_dist = inv_f.groupby("warehouse")["quantity"].sum()
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.pie(wh_dist.values, labels=wh_dist.index,
           colors=PALETTE[:len(wh_dist)], autopct="%1.1f%%",
           startangle=90, wedgeprops={"edgecolor": "white", "linewidth": 1.5})
    ax.set_title("Stock by Warehouse", fontsize=12, fontweight="bold", color="#1e3a5f", pad=10)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close()

# ─────────────────────────────────────────────────────────────────────────────
# Full inventory table (collapsible)
# ─────────────────────────────────────────────────────────────────────────────
with st.expander("🗃️ Full Inventory Table"):
    display_df = inv_f[["product_name","category","quantity","reorder_level",
                         "warehouse","unit_price","supplier_name"]].copy()
    display_df.columns = ["Product","Category","Qty","Reorder Level",
                          "Warehouse","Unit Price","Supplier"]
    st.dataframe(
        display_df.style.format({"Qty": "{:,}", "Reorder Level": "{:,}", "Unit Price": "₹{:.2f}"}),
        use_container_width=True
    )

st.markdown("---")
st.caption("📦 Inventory Analytics Dashboard · Built with Streamlit, Pandas & Matplotlib")
