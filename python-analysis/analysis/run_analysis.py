"""Load the course e-commerce CSVs into DuckDB, run the SQL modules, and export outputs.

The course data is NOT included in this project. Point ECOM_DATA at the folder that
holds the 12 CSV files (Categories, Customers, Employees, Inventory, OrderDetails,
Orders, Payments, Products, Returns, Shipments, Stores, Suppliers).

    set ECOM_DATA=C:\\path\\to\\SQL_Trainer_ECommerce_Project\\Data   (Windows)
    export ECOM_DATA=/path/to/SQL_Trainer_ECommerce_Project/Data      (Linux/macOS)
    python analysis/run_analysis.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("ECOM_DATA", ROOT / "data"))
DB = ROOT / "warehouse" / "ecommerce.duckdb"
OUT = ROOT / "outputs"

TABLES = ["Categories", "Customers", "Employees", "Inventory", "OrderDetails", "Orders",
          "Payments", "Products", "Returns", "Shipments", "Stores", "Suppliers"]
SQL_MODULES = ["01_views.sql", "02_customer_segmentation.sql", "03_product_profitability.sql",
               "04_retention_cohorts.sql", "05_inventory_returns.sql"]
EXPORTS = ["rfm_segment_summary", "customer_rfm", "category_profitability", "store_profitability",
           "product_profitability", "monthly_revenue", "cohort_retention", "store_stockouts",
           "reorder_alerts", "return_rate_by_category", "return_reasons", "returns_data_check"]


def load_tables(con: duckdb.DuckDBPyConnection) -> None:
    for name in TABLES:
        path = DATA / f"{name}.csv"
        if not path.exists():
            sys.exit(f"Missing {path}. Set ECOM_DATA to the folder with the course CSV files.")
        con.execute(f"create or replace table {name.lower()} as "
                    f"select * from read_csv('{path.as_posix()}', header=true)")
        rows = con.execute(f"select count(*) from {name.lower()}").fetchone()[0]
        print(f"loaded {name:<12} {rows:>10,} rows")


def run_modules(con: duckdb.DuckDBPyConnection) -> None:
    for module in SQL_MODULES:
        con.execute((ROOT / "sql" / module).read_text(encoding="utf-8"))
        print(f"ran    sql/{module}")


def export(con: duckdb.DuckDBPyConnection) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in EXPORTS:
        target = OUT / f"{name}.csv"
        con.execute(f"copy (select * from {name}) to '{target.as_posix()}' (header, delimiter ',')")
        print(f"wrote  outputs/{name}.csv")


def headline(con: duckdb.DuckDBPyConnection) -> None:
    q = lambda sql: con.execute(sql).fetchone()
    sales = q("select count(*), round(sum(net_revenue), 2) from sales_lines")
    print(f"\nSales lines: {sales[0]:,}   net revenue: {sales[1]:,.2f}")
    print("Customers with sales:", q("select count(*) from customer_rfm")[0])
    print("Stores with sales:", q("select count(*) from store_profitability")[0])
    print("Reorder alerts:", q("select count(*) from reorder_alerts")[0])


def main() -> None:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB))
    load_tables(con)
    run_modules(con)
    export(con)
    headline(con)
    con.close()


if __name__ == "__main__":
    main()
