# Retail Customer Segmentation using RFM Analytics

End-to-end full-stack analytics pipeline combining a unique 2-year omnichannel retail dataset, deterministic Python & Oracle 26ai `NTILE(5)` scoring, Power BI (`.pbix`), an interactive Streamlit + Plotly web app on Render, 20-customer manual audit, and an automated PDF report.

## Live Links & Submission Assets
- **Live Web Dashboard (Render):** https://hcl-project-02-rfm-customer-2nhl.onrender.com
- **Demo Video Walkthrough (2:14):** https://drive.google.com/file/d/1dWKUM-zpwkt96xwejt4uQuCsj9xMFtQA/view?usp=sharing
- **Complete PDF Report:** [RFM_Customer_Segmentation_Report.pdf](docs/RFM_Customer_Segmentation_Report.pdf)
- **Power BI Dashboard:** [rfm-customer-segmentation.pbix](powerbi/rfm-customer-segmentation.pbix)
- **20-Customer Audit Workbook:** [hand_check_20_customers.xlsx](data/verification/hand_check_20_customers.xlsx)
- **Oracle 26ai FreeSQL Sandbox:** https://freesql.com (Schema: `SAURWISINGH06_SCHEMA_LGI5D`)

## Full-Stack Tech Architecture
- **Data Generation & ETL:** Python (`pandas`, `numpy`, `openpyxl`)
- **Cloud Data Warehouse:** Oracle 26ai FreeSQL (`oracledb` Thin Mode, Star Schema DDL, `NTILE(5)` Views)
- **BI & Web Visualization:** Power BI Desktop (`.pbix`) + Streamlit & Plotly deployed on Render
- **Automated Reporting:** `fpdf2` + `matplotlib` (`generate_pdf_report.py`)


```mermaid
flowchart LR
    A[01_generate_unique_data.py - 15,970 Raw Rows] --> B[02_clean_and_rfm.py - Cleaning and NTILE-5 Scoring]
    B --> C[03_verify_20_customers.py - 20-Row Excel Audit]
    B --> D[04_load_to_oracle.py - Oracle 26ai FreeSQL Star Schema]
    D --> E[vw_customer_rfm_scores and vw_segment_summary]
    B --> F[Power BI .pbix - Slicers and Drill-Down]
    B --> G[app.py on Render - Live Streamlit Web App]
    E --> H[generate_pdf_report.py - Submission PDF Report]
```

## Dashboard Preview

![Dashboard Screenshot](screenshots/Screenshot%202026-12-15%20220708.png)
![Dashboard Screenshot](screenshots/Screenshot%202026-12-16%20200942.png)
![Dashboard Screenshot](screenshots/Screenshot%202026-12-16%20201017.png)
![Dashboard Screenshot](screenshots/Screenshot%202026-12-16%20201125.png)

## Star Schema (Oracle 26ai & Power BI)
```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_TRANSACTIONS : places
    DIM_PRODUCT ||--o{ FACT_TRANSACTIONS : contains
    DIM_CUSTOMER ||--|| VW_CUSTOMER_RFM_SCORES : scored_in
    DIM_RFM_SEGMENT ||--o{ VW_CUSTOMER_RFM_SCORES : classifies
    DIM_CUSTOMER {
        varchar2 customer_id PK
 date signup_date
 varchar2 city
 varchar2 region
 varchar2 city_tier
 varchar2 age_band
 varchar2 preferred_channel
    }
    DIM_PRODUCT {
        varchar2 product_id PK
 varchar2 product_name
 varchar2 category
 number base_price
    }
    FACT_TRANSACTIONS {
        number txn_sk PK
 varchar2 order_id
 date order_date
 varchar2 customer_id FK
 varchar2 product_id FK
 number quantity
 number unit_price
 varchar2 txn_type
 number line_amount
    }
    DIM_RFM_SEGMENT {
        number segment_id PK
 varchar2 segment_name
 number priority_rank
 varchar2 action_playbook
    }
```

## Dataset & Data Quality Audit
| Check | Rows | Handling Rule |
|---|---:|---|
| Raw transaction lines ingested | 15970 | Synthetic 2-year D2C cohort (2024-2025) |
| Exact duplicates removed | 43 | `drop_duplicates()` |
| Null `customer_id` dropped | 60 | Excluded guest checkouts |
| City casing/spaces fixed | 80 | `.str.strip().str.title()` |
| Invalid/zero price removed | 15 | Filtered `unit_price > 0` |
| **Final clean rows** | **15852** | Loaded to Oracle 26ai, Power BI & Render |

## Key Business Insights (2,606 Customers | Rs. 28.03M Net Revenue)
| Segment | Customers | Cust % | Net Revenue (Rs.) | Rev % | Avg Recency | Strategy |
|---|---:|---:|---:|---:|---:|---|
| Champions | 621 | 23.83% | 15,575,431.90 | 55.57% | 22.4 d | VIP early access, no heavy discounting |
| Loyal Customers | 417 | 16.00% | 4,487,835.65 | 16.01% | 136.1 d | Cross-sell bundles & loyalty upgrade |
| New / Promising | 204 | 7.83% | 675,111.00 | 2.41% | 65.3 d | 2nd-order onboarding nudge |
| Need Attention | 307 | 11.78% | 1,114,784.60 | 3.98% | 150.6 d | Category reminder offers |
| At Risk | 403 | 15.46% | 3,949,534.70 | 14.09% | 289.8 d | Win-back voucher before churn |
| Hibernating | 618 | 23.71% | 2,225,976.05 | 7.94% | 361.4 d | Low-cost automated reactivation |
| Refund / Zero-Net | 36 | 1.38% | 0.00 | 0.00% | 263.6 d | Exclude from paid retargeting |

- **Pareto Concentration:** `Champions` + `Loyal Customers` (39.83% of buyers) drive **71.58%** (Rs. 20.06M) of net revenue.
- **High-Value Churn Risk:** `At Risk` holds 403 past frequent buyers worth Rs. 3.95M at 289.8 days avg recency.
- **Oracle vs Python Reconciliation:** Exact 100% match across all 2,606 customers using deterministic `NTILE(5) OVER (... , customer_id ASC)`.
- **Test Cases Verified:** Single-order buyers, full refunds (`CUST99901`), score ties (`CUST90001`-`CUST90005`), and empty segments (`0 buyers` / `LEFT JOIN`).

## Repository Structure & Deliverables
- `python/` - `01_generate_unique_data.py`, `02_clean_and_rfm.py`, `03_verify_20_customers.py`, `04_load_to_oracle.py`
- `sql/` - `01_ddl_star_schema.sql`, `03_rfm_ntile_views.sql`, `04_test_cases_validation.sql`
- `powerbi/` - `rfm-customer-segmentation.pbix` (KPIs, slicers, segment table, drill-down)
- `data/` - `raw/`, `processed/`, and `verification/hand_check_20_customers.xlsx`
- `docs/` - Problem Statement & KPIs, Star Schema, Data Quality Report, Insights Summary, and Full PDF Report
- `app.py` & `.streamlit/` - Live Render interactive web dashboard

## Quick Start Guide
```bash
pip install -r requirements.txt
python python/01_generate_unique_data.py
python python/02_clean_and_rfm.py
python python/03_verify_20_customers.py
python -m streamlit run app.py
python generate_pdf_report.py
```

## Demo Video Walkthrough (2:14)
- **0:00 - 0:25:** Full cohort KPIs (2,606 customers, Rs. 28.03M net revenue, 7.00% refund rate) and North Region + Flagship Store + At Risk slicing showing empty segments preserved at `0 buyers`.
- **0:25 - 1:15:** Interactive Sunburst drill-down (`Region -> City -> Segment`) and West Region Champions analysis.
- **1:15 - 2:14:** Multi-slicer filtering (Mobile App, Age 55+, Central, Tier-2) with live metric recalculation.