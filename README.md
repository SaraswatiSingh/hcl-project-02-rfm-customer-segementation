# Customer Segmentation using RFM (Python, Oracle 26ai SQL & Power BI)

End-to-end retail customer segmentation pipeline built with a unique two-year synthetic omnichannel transaction dataset (`2024-01-01` to `2025-12-31`), deterministic `NTILE(5)` scoring in Python and Oracle 26ai FreeSQL, a 20-customer manual audit workbook, and an interactive Power BI dashboard.

## Tech Stack
- **Python (`pandas`, `numpy`, `openpyxl`, `oracledb`):** Synthetic data generation with controlled anomalies, data cleaning, exact Oracle-aligned `NTILE(5)` scoring, and automated database loading.
- **Oracle 26ai FreeSQL:** Star schema DDL (`DIM_CUSTOMER`, `DIM_PRODUCT`, `DIM_RFM_SEGMENT`, `FACT_TRANSACTIONS`), analytical RFM views (`VW_CUSTOMER_RFM_SCORES`, `VW_SEGMENT_SUMMARY`), and edge-case validation queries.
- **Power BI:** Star-schema relationships, DAX KPI measures, interactive slicers (`region`, `city_tier`), segment size/revenue table, and regional/city drill-down visuals.

## Repository Structure
- `data/raw/` - Raw generated CSVs before cleaning
- `data/processed/` - Cleaned tables, `dq_summary.json`, and RFM outputs
- `data/verification/` - `hand_check_20_customers.xlsx` (20-customer manual verification)
- `python/` - Data generation, cleaning/scoring, verification, and Oracle loader scripts
- `sql/` - Star schema DDL, RFM `NTILE(5)` views, and test case validation queries
- `powerbi/` - `rfm_customer_segmentation.pbix`
- `docs/` - Problem statement & KPIs, Star Schema diagram, Data Quality Report, and Insights Summary

## How to Reproduce
```bash
pip install pandas numpy openpyxl oracledb
python python/01_generate_unique_data.py
python python/02_clean_and_rfm.py
python python/03_verify_20_customers.py
python python/04_load_to_oracle.py
```

## Verification Summary
- **Python vs Oracle SQL:** 100% exact match across all 2,606 customers and all 7 segments (`Champions`: 621, `Loyal Customers`: 417, `At Risk`: 403, `Hibernating`: 618, `Need Attention`: 307, `New / Promising`: 204, `Refund / Zero-Net`: 36).
- **Test Cases Validated:** Single-order buyers, negative refund lines & full-refund zero-net accounts, deterministic score ties (`CUST90001`-`CUST90005`), and empty segment preservation via `LEFT JOIN`.

## Live Links
- Dashboard: https://hcl-project-02-rfm-customer-2nhl.onrender.com
- Demo Video: https://drive.google.com/file/d/1dWKUM-zpwkt96xwejt4uQuCsj9xMFtQA/view?usp=sharing
