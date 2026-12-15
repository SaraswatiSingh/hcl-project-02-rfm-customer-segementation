CREATE OR REPLACE VIEW vw_customer_rfm_scores AS
WITH customer_agg AS (
    SELECT
        f.customer_id,
        MAX(CASE WHEN f.txn_type = 'SALE' THEN f.order_date END) AS last_purchase_date,
        DATE '2026-01-01' - MAX(CASE WHEN f.txn_type = 'SALE' THEN f.order_date END) AS recency_days,
        COUNT(DISTINCT CASE WHEN f.txn_type = 'SALE' THEN f.order_id END) AS frequency,
        ROUND(SUM(f.line_amount), 2) AS monetary,
        ROUND(SUM(CASE WHEN f.line_amount > 0 THEN f.line_amount ELSE 0 END), 2) AS gross_sales,
        ROUND(ABS(SUM(CASE WHEN f.line_amount < 0 THEN f.line_amount ELSE 0 END)), 2) AS refund_amount
    FROM fact_transactions f
    GROUP BY f.customer_id
    HAVING COUNT(DISTINCT CASE WHEN f.txn_type = 'SALE' THEN f.order_id END) > 0
),
scored AS (
    SELECT
        c.*,
        NTILE(5) OVER (ORDER BY c.recency_days DESC, c.customer_id ASC) AS r_score,
        NTILE(5) OVER (ORDER BY c.frequency ASC,     c.customer_id ASC) AS f_score,
        NTILE(5) OVER (ORDER BY c.monetary ASC,      c.customer_id ASC) AS m_score
    FROM customer_agg c
),
segmented AS (
    SELECT
        s.*,
        TO_CHAR(s.r_score) || TO_CHAR(s.f_score) || TO_CHAR(s.m_score) AS rfm_code,
        CASE
            WHEN s.monetary <= 0 THEN 'Refund / Zero-Net'
            WHEN s.r_score >= 4 AND s.f_score >= 4 AND s.m_score >= 4 THEN 'Champions'
            WHEN s.r_score >= 3 AND s.f_score >= 3 AND s.m_score >= 3 THEN 'Loyal Customers'
            WHEN s.r_score >= 4 AND s.f_score <= 2 THEN 'New / Promising'
            WHEN s.r_score <= 2 AND s.f_score >= 3 THEN 'At Risk'
            WHEN s.r_score <= 2 AND s.f_score <= 2 THEN 'Hibernating'
            ELSE 'Need Attention'
        END AS segment_name
    FROM scored s
)
SELECT
    seg.*,
    d.segment_id, d.priority_rank, d.action_playbook,
    dc.city, dc.region, dc.city_tier, dc.age_band, dc.preferred_channel
FROM segmented seg
JOIN dim_rfm_segment d ON seg.segment_name = d.segment_name
JOIN dim_customer dc   ON seg.customer_id = dc.customer_id;

CREATE OR REPLACE VIEW vw_segment_summary AS
SELECT
    d.priority_rank,
    d.segment_name,
    NVL(COUNT(v.customer_id), 0) AS customer_count,
    ROUND(NVL(COUNT(v.customer_id), 0) * 100.0 / NULLIF(SUM(COUNT(v.customer_id)) OVER (), 0), 2) AS customer_pct,
    NVL(SUM(v.monetary), 0) AS total_net_revenue,
    ROUND(NVL(SUM(v.monetary), 0) * 100.0 / NULLIF(SUM(SUM(v.monetary)) OVER (), 0), 2) AS revenue_pct,
    ROUND(NVL(AVG(v.recency_days), 0), 2) AS avg_recency_days
FROM dim_rfm_segment d
LEFT JOIN vw_customer_rfm_scores v ON d.segment_name = v.segment_name
GROUP BY d.priority_rank, d.segment_name
ORDER BY d.priority_rank;