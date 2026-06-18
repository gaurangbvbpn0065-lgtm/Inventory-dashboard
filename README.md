# 📦 Inventory Analytics Dashboard

A simple, clean analytics dashboard built with **Streamlit**, **Pandas**, **Matplotlib**, and **SQLite**.

## Dataset
This project uses the [Inventory Management Dataset](https://www.kaggle.com/datasets/hetulparmar/inventory-management-dataset) from Kaggle.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Create the database tables
```bash
python create_tables.py
```

### 3. Load data into the database

**Option A – Use the Kaggle CSV (real data)**
1. Download the dataset from Kaggle
2. Rename/place the CSV file as `inventory_data.csv` in this folder
3. Run:
```bash
python load_data.py
```

**Option B – Use auto-generated sample data (no Kaggle account needed)**
Just run:
```bash
python load_data.py
```
It will detect that `inventory_data.csv` is missing and generate realistic sample data automatically.

### 4. Launch the dashboard
```bash
streamlit run dashboard.py
```

---

## 📁 Project Structure

```
inventory_dashboard/
│
├── create_tables.py   # Creates SQLite DB + all tables
├── load_data.py       # Loads CSV or generates sample data into DB
├── dashboard.py       # Streamlit dashboard (main app)
├── requirements.txt   # Python dependencies
└── README.md
```

## 📊 Dashboard Features

| Section | Description |
|---|---|
| **KPI Cards** | Total products, units in stock, low-stock alerts, total revenue |
| **Stock by Category** | Bar chart of inventory levels per category |
| **Revenue by Category** | Pie chart of sales revenue split |
| **Monthly Revenue Trend** | Line chart of revenue over time |
| **Top 10 Products** | Horizontal bar chart of highest-stock products |
| **Low Stock Alerts** | Table of products below reorder level |
| **Supplier Insights** | Units supplied per supplier |
| **Warehouse Distribution** | Stock split across warehouses |
| **Full Inventory Table** | Collapsible, filterable data table |

## 🔧 Sidebar Filters

- Filter by **Category**
- Filter by **Warehouse**
- Filter by **Sales Date Range**

---

## Database Schema

```
products   (product_id, product_name, category, unit_price, reorder_level, supplier_id)
suppliers  (supplier_id, supplier_name, contact, region)
inventory  (id, product_id, quantity, warehouse, last_updated)
sales      (sale_id, product_id, quantity_sold, sale_date, revenue)
```
