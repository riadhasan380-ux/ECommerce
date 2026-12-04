"""Checks on the analysis outputs. They run against the warehouse built by run_analysis.py.

    python -m pytest -q

The independent recomputation needs the course CSVs (ECOM_DATA). It is skipped if they are missing.
"""

import os
from pathlib import Path

import duckdb
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "ecommerce.duckdb"
DATA = Path(os.environ.get("ECOM_DATA", ROOT / "data"))


@pytest.fixture(scope="module")
def con():
    if not DB.exists():
        pytest.skip("warehouse not built; run analysis/run_analysis.py first")
    connection = duckdb.connect(str(DB), read_only=True)
    yield connection
    connection.close()


def test_rfm_scores_are_between_1_and_5(con):
    bad = con.execute("""
        select count(*) from customer_rfm
        where r_score not between 1 and 5 or f_score not between 1 and 5 or m_score not between 1 and 5
    """).fetchone()[0]
    assert bad == 0


def test_every_customer_has_one_segment(con):
    total = con.execute("select count(*) from customer_rfm").fetchone()[0]
    in_summary = con.execute("select sum(customers) from rfm_segment_summary").fetchone()[0]
    assert total == in_summary


def test_retention_is_100_percent_in_first_month_and_within_0_to_100(con):
    month0 = con.execute("select count(*) from cohort_retention where month_index = 0 and retention_pct <> 100").fetchone()[0]
    out_of_range = con.execute("select count(*) from cohort_retention where retention_pct < 0 or retention_pct > 100").fetchone()[0]
    assert month0 == 0
    assert out_of_range == 0


def test_margins_are_between_0_and_100(con):
    bad = con.execute("""
        select count(*) from category_profitability
        where gross_margin_pct <= 0 or gross_margin_pct >= 100
    """).fetchone()[0]
    assert bad == 0


def test_sales_total_matches_independent_recompute(con):
    if not (DATA / "Orders.csv").exists():
        pytest.skip("course CSVs not available (set ECOM_DATA)")
    orders = pd.read_csv(DATA / "Orders.csv")
    lines = pd.read_csv(DATA / "OrderDetails.csv")
    products = pd.read_csv(DATA / "Products.csv", encoding="utf-8-sig")
    ok = orders[(orders["OrderStatus"].isin(["Completed", "Shipped"])) & (orders["PaymentStatus"] == "Paid")]
    merged = lines.merge(ok[["OrderID"]], on="OrderID").merge(products[["ProductID", "UnitCost"]], on="ProductID")
    recomputed = (merged["Quantity"] * merged["UnitPrice"] * (1 - merged["DiscountPct"] / 100.0)).sum()
    in_db = con.execute("select sum(net_revenue) from sales_lines").fetchone()[0]
    assert in_db == pytest.approx(recomputed, rel=1e-9, abs=0.01)


def test_returns_data_check_counts_are_consistent(con):
    total, matched = con.execute(
        "select returns_total, returns_matching_valid_sale_line from returns_data_check").fetchone()
    assert 0 <= matched <= total
    assert total == con.execute("select count(*) from returns").fetchone()[0]
