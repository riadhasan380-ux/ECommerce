"""Build one interactive HTML dashboard from the output tables (Plotly, no server needed).

These are Python-rendered previews. They are NOT a Power BI report. The Power BI (.pbix)
version needs Windows and Power BI Desktop and has not been built yet.

Run after run_analysis.py and forecast.py:  python analysis/build_dashboard.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / f"{name}.csv")


def revenue_chart() -> go.Figure:
    monthly = read("monthly_revenue")
    monthly["order_month"] = pd.to_datetime(monthly["order_month"])
    full = monthly.iloc[:-1]  # drop the partial last month
    backtest = read("forecast_backtest")
    projection = read("forecast_next_6_months")
    backtest["order_month"] = pd.to_datetime(backtest["order_month"])
    projection["order_month"] = pd.to_datetime(projection["order_month"])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=full["order_month"], y=full["net_revenue"], name="Actual (full months)",
                             mode="lines+markers"))
    fig.add_trace(go.Scatter(x=backtest["order_month"], y=backtest["holt_winters"],
                             name="Holdout forecast (Holt-Winters)", mode="lines", line=dict(dash="dot")))
    fig.add_trace(go.Scatter(x=projection["order_month"], y=projection["holt_winters"],
                             name="Next 6 months (Holt-Winters)", mode="lines", line=dict(dash="dash")))
    fig.update_layout(title="Monthly net revenue, actual and forecast (currency as in dataset)",
                      yaxis_title="Net revenue", hovermode="x unified")
    return fig


def rfm_chart() -> go.Figure:
    segments = read("rfm_segment_summary")
    fig = go.Figure(go.Bar(x=segments["segment"], y=segments["customers"],
                           text=segments["pct_of_customers"].astype(str) + "%", textposition="outside"))
    fig.update_layout(title="Customers by RFM segment", yaxis_title="Customers")
    return fig


def category_chart() -> go.Figure:
    margin = read("category_profitability").sort_values("gross_margin_pct", ascending=False)
    returns = read("return_rate_by_category").set_index("CategoryName").reindex(margin["CategoryName"])
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Gross margin %", "Return rate % (matched returns)"))
    fig.add_trace(go.Bar(x=margin["CategoryName"], y=margin["gross_margin_pct"], name="Gross margin %"),
                  row=1, col=1)
    fig.add_trace(go.Bar(x=margin["CategoryName"], y=returns["return_rate_pct"].values,
                         name="Return rate %"), row=1, col=2)
    fig.update_layout(title="Profitability and returns by category", showlegend=False)
    return fig


def retention_chart() -> go.Figure:
    cohorts = read("cohort_retention")
    cohorts = cohorts[cohorts["month_index"] <= 12]
    grid = cohorts.pivot(index="cohort_month", columns="month_index", values="retention_pct")
    fig = go.Figure(go.Heatmap(z=grid.values, x=[f"M{c}" for c in grid.columns],
                               y=[str(v)[:7] for v in grid.index], colorscale="Blues",
                               colorbar=dict(title="Retention %")))
    fig.update_layout(title="Monthly retention cohorts (M0 = first purchase month)",
                      yaxis_title="Cohort month", xaxis_title="Months since first purchase")
    return fig


def stockout_chart() -> go.Figure:
    stores = read("store_stockouts").sort_values("stockout_pct", ascending=True).tail(10)
    fig = go.Figure(go.Bar(x=stores["stockout_pct"], y=stores["StoreName"], orientation="h"))
    fig.update_layout(title="Top 10 stores by stockout rate (% of store-product-days)",
                      xaxis_title="Stockout %")
    return fig


def main() -> None:
    charts = [revenue_chart(), rfm_chart(), category_chart(), retention_chart(), stockout_chart()]
    parts = [
        "<html><head><meta charset='utf-8'><title>E-commerce analytics: preview dashboard</title>"
        "<style>body{font-family:Arial,sans-serif;max-width:1100px;margin:24px auto;color:#000}"
        "h1{font-size:22px}p{font-size:13px;color:#333}</style></head><body>",
        "<h1>E-commerce analytics: preview dashboard</h1>",
        "<p>Python-rendered preview of the SQL outputs. Course-supplied data. Not a Power BI report.</p>",
    ]
    for index, fig in enumerate(charts):
        parts.append(fig.to_html(full_html=False, include_plotlyjs=(index == 0)))
    parts.append("</body></html>")
    target = OUT / "dashboard.html"
    target.write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
