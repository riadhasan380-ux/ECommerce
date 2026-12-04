# E-Commerce Analysis in Python

## Overview
Python and SQL (DuckDB) analysis of the same course dataset. It includes a pandas test that recomputes total net revenue from the raw CSV files and compares it to the SQL result.

## Technologies
- Python
- pandas
- DuckDB
- pytest

## Setup
```
pip install -r requirements.txt
set ECOM_DATA=C:\path\to\course\Data
python analysis/run_analysis.py
python -m pytest -q
```

The course data is not included.
