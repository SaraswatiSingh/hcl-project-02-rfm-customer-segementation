# Problem Statement and KPI Definitions

## Business Problem
In retail and e-commerce, sending the same promotional discount to every customer wastes marketing budget and reduces margins on repeat buyers who would have purchased at full price anyway. At the same time, high-value customers who have stopped ordering go unnoticed until they churn permanently.

The goal of this project is to group 2,606 omnichannel retail customers into clear behavioral segments using **RFM (Recency, Frequency, Monetary)** analysis across a two-year transaction window (`2024-01-01` to `2025-12-31`, evaluated as of `2026-01-01`).

## KPI Definitions
- **Recency (Days):** Number of days between the snapshot date (`2026-01-01`) and a customer's most recent completed `SALE` order. Lower values indicate recent activity (Score 5 = most recent).
- **Frequency:** Count of distinct `SALE` order IDs per customer. Refund credit notes (`-R`) are excluded from order frequency so returns do not inflate loyalty.
- **Monetary (Net Revenue):** Sum of `quantity * unit_price` across all transactions (`SALE` + `REFUND`) for each customer. Full refunds reduce net monetary value to zero or below.
- **Refund Rate (%):** `Total Refund Value / Gross Sales Value`.
- **Scoring Method:** Deterministic `NTILE(5)` ranking across Recency (descending), Frequency (ascending), and Monetary (ascending), using `customer_id ASC` as a tie-breaker so Python and Oracle SQL produce identical scores.

## Segment Rules (7 Mutually Exclusive Segments)
| Segment | Rule | Recommended Action |
|---|---|---|
| Champions | `R >= 4, F >= 4, M >= 4` | Early access, referral rewards, avoid heavy discounts |
| Loyal Customers | `R >= 3, F >= 3, M >= 3` | Cross-sell bundles and tier upgrades |
| New / Promising | `R >= 4, F <= 2` | Onboarding sequence and 2nd-order nudge within 21 days |
| Need Attention | Remaining mid-score mix | Category-specific reminders |
| At Risk | `R <= 2, F >= 3` | Win-back vouchers before churn |
| Hibernating | `R <= 2, F <= 2` | Low-cost reactivation campaigns |
| Refund / Zero-Net | `Monetary <= 0` | Feedback outreach; exclude from paid retargeting |
