# E-Commerce Analytics in Python (DuckDB, pandas, pytest)

Second part of the ECommerce project. It reruns the analysis on the same course dataset with SQL (DuckDB) and Python, and adds automated checks, including a pandas test that recomputes total net revenue straight from the raw CSV files.

![Dashboard preview](screenshots/dashboard.png)

**Data source:** the course-supplied SQL Server training dataset (12 CSV tables: 120,000 orders, 417,896 order lines, 30,000 customers, 500 products). The data is **not included** in this project. Place the course `Data` folder where `ECOM_DATA` points. The T-SQL answers to the course's questions are in the root of this repository.
**Currency:** the dataset does not state a currency. Figures are shown as given.
**Tools:** SQL (DuckDB dialect), Python (pandas, statsmodels, Plotly), pytest.
**Not done yet:** the Power BI (.pbix) version. It needs Windows and Power BI Desktop. The dashboard here is a Python-rendered preview.

## What each module answers

| Module | SQL file | Question |
|---|---|---|
| Sales definition | `sql/01_views.sql` | Which order lines count as sales, and what is net revenue |
| Segmentation | `sql/02_customer_segmentation.sql` | Which customers are Champions, Loyal, At risk or Lost (RFM) |
| Profitability | `sql/03_product_profitability.sql` | Which categories, stores and products make the most gross profit |
| Retention | `sql/04_retention_cohorts.sql` | How many customers from each first-purchase month come back |
| Inventory and returns | `sql/05_inventory_returns.sql` | Where stock runs out, which products need reordering, and what is returned and why |
| Forecast | `analysis/forecast.py` | What monthly net revenue is likely over the next six months |

## Definitions

- **Sales line:** an order line whose order is `Completed` or `Shipped` and whose payment is `Paid`. That is 298,992 of 417,896 lines.
- **Net revenue:** quantity × unit price × (1 − discount %). Discounts are 0–20.
- **Gross profit:** net revenue − quantity × current unit cost. The dataset has no historical cost, so this is an approximation.
- **RFM:** recency (days since last sale), frequency (orders), and monetary (net revenue). Each is split into five buckets with NTILE(5).
- **Return rate:** returned units ÷ sold units, counting only returns that match a valid sales line (same order and product). 2,995 of 4,261 returns match. The other 1,266 are reported in `returns_data_check` and left out of the rate.
- **Full month:** a month that ends before the last order date. August 2026 has only three days of data, so it is excluded from the forecast's training data.

## Results from the run

- **Segments:** 28,255 customers have at least one sale. Lost (23.5%), Champions (22.1%) and Recent, low frequency (18.0%) are the three largest groups. Champions average 2.2 million in net revenue, against 0.7 million for Lost. Segment sizes depend on the scoring choices below.
- **Margins:** overall gross margin is 19.1%. By category it ranges from 16.8% (Electronics) to 21.2% (Accessories). Store 009 has the highest store margin at 19.6%.
- **Returns:** matched return rates are between 0.45% and 0.55% in every category. The six reasons are close in size: Late Delivery 17.2%, Defective 17.1%, Wrong Item 16.9%, Size Issue 16.7%, Customer Changed Mind 16.2% and Damaged 15.9%. Each share is of matched returns.
- **Retention:** on average, about 6% of each cohort buys again in the month after the first purchase, and the rate barely changes at months 3, 6 and 12 (6.3%, 6.5%, 6.6%). Most customers buy once.
- **Inventory:** the average store stockout rate is 0.48% of store-product-days, between 0.38% and 0.63%. On the latest stock date (20 May 2026), 4,821 store-products were below their reorder level.
- **Forecast:** on the last six full months (February to July 2026), Holt-Winters had a MAPE of 2.31%, against 3.02% for seasonal naive. Six months is a short test, so treat the forecast as indicative. The projection for August 2026 to January 2027 is about 900–943 million per month.

## How to run

```bash
pip install -r requirements.txt
export ECOM_DATA=/path/to/SQL_Trainer_ECommerce_Project/Data      # Windows: set ECOM_DATA=...
python analysis/run_analysis.py      # loads the CSVs, runs the SQL modules, writes outputs/*.csv
python analysis/forecast.py          # holdout test and six-month projection
python analysis/build_dashboard.py   # writes outputs/dashboard.html
python -m pytest -q                  # six checks, including an independent recomputation of sales
```

## Checks

- RFM scores are between 1 and 5, and every customer is in one segment.
- Retention is 100% in the first month and always between 0% and 100%.
- Margins are between 0% and 100%.
- Total net revenue matches an independent pandas recomputation from the raw CSVs.
- Return counts are internally consistent.

## Limits

- Cost is the current unit cost, not the cost at the time of sale.
- **RFM scoring is a simplification.** Frequency takes only 12 distinct values (1 to 12 orders), so each NTILE(5) bucket boundary often falls inside a group of customers with the same order count. CustomerID breaks those ties, which makes the output reproducible but arbitrary at the boundary. A rank-based score on distinct values would be more defensible. Treat segment sizes as approximate.
- The return rate uses only matched returns. The unmatched 1,266 returns may be real but cannot be tied to a sale in this data.
- The forecast is tested on six months only. Holt-Winters beat seasonal naive on that test, but that does not establish a reliable forecast.
- The dashboard is a static preview built with Plotly. It is not connected to a live source. `outputs/dashboard.html` is not committed because of its size; run `analysis/build_dashboard.py` to create it.

## Notes

Parts of the SQL and Python code were drafted with AI help, then run and checked against the data.
