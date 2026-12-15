# Star Schema & Data Model

The analytical warehouse follows a star schema design stored in Oracle 26ai FreeSQL and mirrored in Power BI:

- **Fact Table:** `FACT_TRANSACTIONS` (grain: one line item per order/refund)
- **Dimension Tables:** `DIM_CUSTOMER`, `DIM_PRODUCT`, `DIM_RFM_SEGMENT`
- **Analytical Views:** `VW_CUSTOMER_RFM_SCORES` (uses `NTILE(5)` window functions), `VW_SEGMENT_SUMMARY` (`LEFT JOIN` from `DIM_RFM_SEGMENT` to handle empty segments cleanly)

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_TRANSACTIONS : places
    DIM_PRODUCT  ||--o{ FACT_TRANSACTIONS : contains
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
        varchar2 channel
        number line_amount
    }
    DIM_RFM_SEGMENT {
        number segment_id PK
        varchar2 segment_name
        number priority_rank
        varchar2 action_playbook
    }
```
