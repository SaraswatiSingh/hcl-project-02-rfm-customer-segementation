-- 1. Segment Summary
SELECT * FROM vw_segment_summary;

-- 2. Test Case: Single-Order Customers
SELECT segment_name, COUNT(*) AS single_order_customers, ROUND(AVG(monetary), 2) AS avg_spend
FROM vw_customer_rfm_scores
WHERE frequency = 1
GROUP BY segment_name;

-- 3. Test Case: Refunds & Zero-Net Customers
SELECT customer_id, frequency, gross_sales, refund_amount, monetary, r_score, f_score, m_score, segment_name
FROM vw_customer_rfm_scores
WHERE refund_amount > 0
ORDER BY monetary ASC
FETCH FIRST 10 ROWS ONLY;

-- 4. Test Case: Deterministic Ties in Scores (CUST90001 - CUST90005)
SELECT customer_id, recency_days, frequency, monetary, r_score, f_score, m_score, segment_name
FROM vw_customer_rfm_scores
WHERE customer_id LIKE 'CUST9000%'
ORDER BY customer_id;

-- 5. Test Case: Empty Segments Handling (Filter slice showing 0 count cleanly)
SELECT
    d.segment_name,
    COUNT(v.customer_id) AS jaipur_55plus_customers,
    NVL(SUM(v.monetary), 0) AS revenue
FROM dim_rfm_segment d
LEFT JOIN vw_customer_rfm_scores v
    ON d.segment_name = v.segment_name
   AND v.city = 'Jaipur'
   AND v.age_band = '55+'
GROUP BY d.priority_rank, d.segment_name
ORDER BY d.priority_rank;