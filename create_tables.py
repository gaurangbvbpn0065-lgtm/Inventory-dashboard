"""
create_tables.py
----------------
Creates the SQLite database and all required tables for the
Inventory Management Dashboard.

Run this FIRST before load_data.py
"""

import sqlite3
import os

DB_PATH = "inventory.db"


def create_tables():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # ── Products ──────────────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id      TEXT PRIMARY KEY,
            product_name    TEXT NOT NULL,
            category        TEXT,
            unit_price      REAL,
            reorder_level   INTEGER,
            supplier_id     TEXT
        )
    """)

    # ── Suppliers ─────────────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            supplier_id     TEXT PRIMARY KEY,
            supplier_name   TEXT NOT NULL,
            contact         TEXT,
            region          TEXT
        )
    """)

    # ── Inventory (current stock) ─────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id      TEXT,
            quantity        INTEGER,
            warehouse       TEXT,
            last_updated    TEXT,
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)

    # ── Sales transactions ────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            sale_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id      TEXT,
            quantity_sold   INTEGER,
            sale_date       TEXT,
            revenue         REAL,
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)

    conn.commit()
    conn.close()
    print(f"✅  Database '{DB_PATH}' and all tables created successfully.")


if __name__ == "__main__":
    create_tables()
