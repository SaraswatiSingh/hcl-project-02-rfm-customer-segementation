# Data Quality Report

To avoid reusing common public Kaggle dumps, we generated a two-year omnichannel retail dataset (`2024-01-01` to `2025-12-31`) with realistic data defects and edge cases injected prior to cleaning.

## Cleaning Audit Summary
| Check | Rows Affected | Handling Rule |
|---|---:|---|
| Raw transaction lines ingested | 15970 | Baseline input from `transactions_raw.csv` |
| Exact duplicate rows | 43 | Removed via `drop_duplicates()` |
| Missing `customer_id` (guest checkouts) | 60 | Excluded because RFM requires tracked customer identity |
| Inconsistent `city` casing/spaces | 80 | Standardized using `.str.strip().str.title()` |
| Zero or invalid `unit_price` | 15 | Filtered out (`unit_price > 0`) |
| **Final clean transaction lines** | **15852** | Loaded into `FACT_TRANSACTIONS` and Power BI |

## Edge-Case Test Results (Verified in Python & Oracle SQL)
1. **Single-order customers:** Successfully scored without division or percentile errors and placed in `New / Promising`, `Need Attention`, or `Hibernating` based on recency and spend.
2. **Refunds & Zero-Net spend:** Negative return lines (`txn_type = 'REFUND'`) properly reduced net monetary value; 36 full-refund customers (including test case `CUST99901`) were isolated into `Refund / Zero-Net`.
3. **Score ties:** Customers `CUST90001` through `CUST90005` (identical recency = 47 days, frequency = 2, monetary = 2,998.00) received identical deterministic `4-3-2` scores across Python and Oracle `NTILE(5)`.
4. **Empty segments:** Using `LEFT JOIN` from `DIM_RFM_SEGMENT` in `VW_SEGMENT_SUMMARY` ensures filtered slices (e.g., `Jaipur` + `Age 55+`) return `0` instead of dropping segment labels.
5. **20-customer manual audit:** Recomputing R, F, M values in `data/verification/hand_check_20_customers.xlsx` matched Python and Oracle SQL output for all 20 sample customers.
