"""Monthly net revenue forecast with a holdout test.

- Only full months are used. The last month in the data is partial, so it is dropped.
- Two models are compared on the last 6 full months (the holdout):
    1. Seasonal naive: each month equals the same month one year earlier.
    2. Holt-Winters: additive trend and additive yearly season (12 months).
- The lower-error model is reported as the preferred model. Both projections are saved.

Run after analysis/run_analysis.py:  python analysis/forecast.py
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "ecommerce.duckdb"
OUT = ROOT / "outputs"
HOLDOUT_MONTHS = 6
HORIZON_MONTHS = 6
SEASON = 12


def load_full_months() -> pd.Series:
    con = duckdb.connect(str(DB), read_only=True)
    monthly = con.execute("select order_month, net_revenue from monthly_revenue").df()
    last_order = con.execute("select max(order_date) from sales_lines").fetchone()[0]
    con.close()
    monthly["order_month"] = pd.to_datetime(monthly["order_month"])
    partial_month = pd.Timestamp(last_order).replace(day=1)
    full = monthly[monthly["order_month"] < partial_month].set_index("order_month")["net_revenue"]
    return full.asfreq("MS")


def seasonal_naive(history: pd.Series, steps: int) -> pd.Series:
    values = []
    extended = history.copy()
    for step in range(steps):
        next_month = extended.index[-1] + pd.DateOffset(months=1)
        value = extended.iloc[-SEASON]
        values.append(value)
        extended.loc[next_month] = value
    index = pd.date_range(history.index[-1] + pd.DateOffset(months=1), periods=steps, freq="MS")
    return pd.Series(values, index=index)


def holt_winters(history: pd.Series, steps: int) -> pd.Series:
    model = ExponentialSmoothing(history, trend="add", seasonal="add", seasonal_periods=SEASON,
                                 initialization_method="estimated").fit()
    forecast = model.forecast(steps)
    forecast.index = pd.date_range(history.index[-1] + pd.DateOffset(months=1), periods=steps, freq="MS")
    return forecast


def error_metrics(actual: pd.Series, predicted: pd.Series) -> dict:
    mape = float(np.mean(np.abs((actual - predicted) / actual)) * 100)
    mae = float(np.mean(np.abs(actual - predicted)))
    return {"mape_pct": round(mape, 2), "mae": round(mae, 2)}


def main() -> None:
    series = load_full_months()
    train, test = series.iloc[:-HOLDOUT_MONTHS], series.iloc[-HOLDOUT_MONTHS:]
    print(f"Full months: {series.index[0]:%Y-%m} to {series.index[-1]:%Y-%m} ({len(series)} months)")

    pred_sn = seasonal_naive(train, HOLDOUT_MONTHS)
    pred_hw = holt_winters(train, HOLDOUT_MONTHS)
    pred_sn.index = test.index
    pred_hw.index = test.index

    metrics = {
        "seasonal_naive": error_metrics(test, pred_sn),
        "holt_winters": error_metrics(test, pred_hw),
    }
    preferred = min(metrics, key=lambda name: metrics[name]["mape_pct"])
    print("Holdout (last 6 full months):")
    for name, m in metrics.items():
        print(f"  {name:<15} MAPE {m['mape_pct']:>6.2f}%   MAE {m['mae']:>16,.2f}")
    print(f"  preferred: {preferred}")

    backtest = pd.DataFrame({"actual": test, "seasonal_naive": pred_sn, "holt_winters": pred_hw})
    backtest.index.name = "order_month"

    future_sn = seasonal_naive(series, HORIZON_MONTHS)
    future_hw = holt_winters(series, HORIZON_MONTHS)
    projection = pd.DataFrame({"seasonal_naive": future_sn, "holt_winters": future_hw})
    projection.index.name = "order_month"

    OUT.mkdir(parents=True, exist_ok=True)
    backtest.round(2).to_csv(OUT / "forecast_backtest.csv")
    projection.round(2).to_csv(OUT / "forecast_next_6_months.csv")
    pd.DataFrame(metrics).T.assign(preferred=lambda d: d.index == preferred).to_csv(
        OUT / "forecast_metrics.csv")
    print(f"Next {HORIZON_MONTHS} months ({preferred} is the preferred model):")
    print(projection.round(0).to_string())


if __name__ == "__main__":
    main()
