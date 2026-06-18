"""
load_data.py
------------
Loads the Kaggle Inventory Management Dataset CSV into the local
SQLite database created by create_tables.py.

Dataset: https://www.kaggle.com/datasets/hetulparmar/inventory-management-dataset

Steps:
  1. Download the dataset CSV from Kaggle and place it in this folder as
     'inventory_data.csv'   OR   let this script generate sample data
     automatically so you can test the dashboard right away.
  2. Run:  python load_data.py

The script is idempotent – running it multiple times clears old data first.
"""

import sqlite3
import pandas as pd
import numpy as np
import os
import random
from datetime import datetime, timedelta

DB_PATH = "inventory.db"
CSV_PATH = "inventory_data.csv"   # ← drop the Kaggle CSV here


# ─────────────────────────────────────────────────────────────────────────────
# Helper – generate realistic sample data when the CSV is absent
# ─────────────────────────────────────────────────────────────────────────────
def generate_sample_data():
    random.seed(42)
    np.random.seed(42)

    categories   = ["Electronics", "Clothing", "Food", "Furniture", "Sports", "Books", "Tools"]
    warehouses   = ["Warehouse A", "Warehouse B", "Warehouse C"]
    regions      = ["North", "South", "East", "West"]

    suppliers = pd.DataFrame({
        "supplier_id":   [f"SUP{i:03d}" for i in range(1, 11)],
        "supplier_name": [f"Supplier {chr(64+i)}" for i in range(1, 11)],
        "contact":       [f"contact{i}@supplier.com" for i in range(1, 11)],
        "region":        [random.choice(regions) for _ in range(10)],
    })

    products = pd.DataFrame({
        "product_id":    [f"PRD{i:03d}" for i in range(1, 51)],
        "product_name":  [f"Product {i:02d}" for i in range(1, 51)],
        "category":      [random.choice(categories) for _ in range(50)],
        "unit_price":    np.round(np.random.uniform(5, 500, 50), 2),
        "reorder_level": np.random.randint(10, 100, 50),
        "supplier_id":   [random.choice(suppliers["supplier_id"].tolist()) for _ in range(50)],
    })

    inventory = pd.DataFrame({
        "product_id":   products["product_id"].tolist(),
        "quantity":     np.random.randint(0, 500, 50),
        "warehouse":    [random.choice(warehouses) for _ in range(50)],
        "last_updated": [(datetime.today() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d")
                         for _ in range(50)],
    })

    # Generate ~500 sales rows spread over last 6 months
    base_date = datetime.today()
    sales_rows = []
    for _ in range(500):
        prod  = products.sample(1).iloc[0]
        qty   = random.randint(1, 20)
        date  = base_date - timedelta(days=random.randint(0, 180))
        sales_rows.append({
            "product_id":    prod["product_id"],
            "quantity_sold": qty,
            "sale_date":     date.strftime("%Y-%m-%d"),
            "revenue":       round(qty * prod["unit_price"], 2),
        })
    sales = pd.DataFrame(sales_rows)

    return suppliers, products, inventory, sales


# ─────────────────────────────────────────────────────────────────────────────
# Helper – parse the real Kaggle CSV
# ─────────────────────────────────────────────────────────────────────────────
def load_from_csv(path):
    df = pd.read_csv(path)
    print(f"   CSV columns: {df.columns.tolist()}")

    # Normalise column names
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Map Kaggle columns → our schema (adjust if needed)
    col_map = {
        "product_id":    ["product_id", "item_id", "id"],
        "product_name":  ["product_name", "item_name", "name", "product"],
        "category":      ["category", "product_category", "type"],
        "unit_price":    ["unit_price", "price", "cost"],
        "reorder_level": ["reorder_level", "reorder_point", "min_stock"],
        "supplier_id":   ["supplier_id", "supplier", "vendor_id"],
        "quantity":      ["quantity", "stock", "quantity_in_stock", "stock_quantity"],
        "warehouse":     ["warehouse", "location", "store"],
    }

    def find_col(options):
        for o in options:
            if o in df.columns:
                return o
        return None

    pid_col  = find_col(col_map["product_id"])
    name_col = find_col(col_map["product_name"])
    cat_col  = find_col(col_map["category"])
    price_col= find_col(col_map["unit_price"])
    rl_col   = find_col(col_map["reorder_level"])
    sup_col  = find_col(col_map["supplier_id"])
    qty_col  = find_col(col_map["quantity"])
    wh_col   = find_col(col_map["warehouse"])

    if pid_col is None:
        df["product_id"] = [f"PRD{i:03d}" for i in range(len(df))]
        pid_col = "product_id"

    products = pd.DataFrame({
        "product_id":   df[pid_col].astype(str),
        "product_name": df[name_col].astype(str)  if name_col  else "Unknown",
        "category":     df[cat_col].astype(str)   if cat_col   else "Uncategorized",
        "unit_price":   pd.to_numeric(df[price_col], errors="coerce").fillna(0) if price_col else 0,
        "reorder_level":pd.to_numeric(df[rl_col],   errors="coerce").fillna(50).astype(int) if rl_col else 50,
        "supplier_id":  df[sup_col].astype(str)   if sup_col   else "SUP001",
    }).drop_duplicates("product_id")

    supplier_ids = products["supplier_id"].unique()
    suppliers = pd.DataFrame({
        "supplier_id":   supplier_ids,
        "supplier_name": [f"Supplier {s}" for s in supplier_ids],
        "contact":       [f"contact@{s.lower()}.com" for s in supplier_ids],
        "region":        ["N/A"] * len(supplier_ids),
    })

    inventory = pd.DataFrame({
        "product_id":   df[pid_col].astype(str),
        "quantity":     pd.to_numeric(df[qty_col], errors="coerce").fillna(0).astype(int) if qty_col else 0,
        "warehouse":    df[wh_col].astype(str) if wh_col else "Main Warehouse",
        "last_updated": datetime.today().strftime("%Y-%m-%d"),
    })

    # Synthesize sales from inventory data
    import random, numpy as np
    random.seed(42); np.random.seed(42)
    base_date = datetime.today()
    sales_rows = []
    for _, row in products.iterrows():
        for _ in range(random.randint(3, 15)):
            qty  = random.randint(1, 10)
            date = base_date - timedelta(days=random.randint(0, 180))
            sales_rows.append({
                "product_id":    row["product_id"],
                "quantity_sold": qty,
                "sale_date":     date.strftime("%Y-%m-%d"),
                "revenue":       round(qty * row["unit_price"], 2),
            })
    sales = pd.DataFrame(sales_rows)

    return suppliers, products, inventory, sales


# ─────────────────────────────────────────────────────────────────────────────
# Main loader
# ─────────────────────────────────────────────────────────────────────────────
def load_data():
    if not os.path.exists(DB_PATH):
        print("⚠️  Database not found. Run create_tables.py first.")
        return

    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()

    # Clear existing data
    for table in ["sales", "inventory", "products", "suppliers"]:
        cur.execute(f"DELETE FROM {table}")
    conn.commit()

    if os.path.exists(CSV_PATH):
        print(f"📂  Loading data from '{CSV_PATH}' …")
        suppliers, products, inventory, sales = load_from_csv(CSV_PATH)
    else:
        print("ℹ️  CSV not found – generating sample data …")
        suppliers, products, inventory, sales = generate_sample_data()

    suppliers.to_sql("suppliers", conn, if_exists="append", index=False)
    products.to_sql("products",  conn, if_exists="append", index=False)
    inventory.to_sql("inventory",conn, if_exists="append", index=False)
    sales.to_sql("sales",        conn, if_exists="append", index=False)

    conn.commit()
    conn.close()

    print(f"✅  Loaded: {len(suppliers)} suppliers | {len(products)} products | "
          f"{len(inventory)} inventory rows | {len(sales)} sales records")
    print("   Run:  streamlit run dashboard.py")


if __name__ == "__main__":
    load_data()
