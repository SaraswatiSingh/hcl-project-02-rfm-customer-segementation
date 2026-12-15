import csv
import oracledb

DB_USER = "SAURWISINGH06_SCHEMA_LGI5D"
DB_DSN = "tcps://db.freesql.com:2484/26ai_un3c1"
DB_PASS = input("Apna FreeSQL Password paste karke Enter dabao: ").strip()

print("Connecting to Oracle FreeSQL...")
conn = oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
cur = conn.cursor()
print("Connected!")

# 1. Drop old objects safely if re-running
for stmt in [
    "DROP VIEW vw_segment_summary",
    "DROP VIEW vw_customer_rfm_scores",
    "DROP TABLE fact_transactions CASCADE CONSTRAINTS",
    "DROP TABLE dim_customer CASCADE CONSTRAINTS",
    "DROP TABLE dim_product CASCADE CONSTRAINTS",
    "DROP TABLE dim_rfm_segment CASCADE CONSTRAINTS",
]:
    try:
        cur.execute(stmt)
    except oracledb.DatabaseError:
        pass

# 2. Create Star Schema Tables
cur.execute("""
CREATE TABLE dim_customer (
    customer_id       VARCHAR2(20)  PRIMARY KEY,
    signup_date       DATE          NOT NULL,
    city              VARCHAR2(50)  NOT NULL,
    region            VARCHAR2(30)  NOT NULL,
    city_tier         VARCHAR2(20)  NOT NULL,
    age_band          VARCHAR2(15)  NOT NULL,
    preferred_channel VARCHAR2(30)  NOT NULL
)""")

cur.execute("""
CREATE TABLE dim_product (
    product_id   VARCHAR2(20)  PRIMARY KEY,
    product_name VARCHAR2(100) NOT NULL,
    category     VARCHAR2(50)  NOT NULL,
    base_price   NUMBER(10, 2) NOT NULL
)""")

cur.execute("""
CREATE TABLE dim_rfm_segment (
    segment_id      NUMBER(2)     PRIMARY KEY,
    segment_name    VARCHAR2(40)  NOT NULL UNIQUE,
    priority_rank   NUMBER(2)     NOT NULL,
    action_playbook VARCHAR2(200) NOT NULL
)""")

cur.execute("""
CREATE TABLE fact_transactions (
    txn_sk       NUMBER(10)    PRIMARY KEY,
    order_id     VARCHAR2(30)  NOT NULL,
    order_date   DATE          NOT NULL,
    customer_id  VARCHAR2(20)  NOT NULL,
    product_id   VARCHAR2(20)  NOT NULL,
    quantity     NUMBER(6)     NOT NULL,
    unit_price   NUMBER(10, 2) NOT NULL,
    txn_type     VARCHAR2(15)  NOT NULL,
    channel      VARCHAR2(30)  NOT NULL,
    payment_mode VARCHAR2(30)  NOT NULL,
    city         VARCHAR2(50)  NOT NULL,
    line_amount  NUMBER(12, 2) NOT NULL,
    CONSTRAINT fk_fact_cust FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id),
    CONSTRAINT fk_fact_prod FOREIGN KEY (product_id)  REFERENCES dim_product(product_id)
)""")

cur.execute("CREATE INDEX idx_fact_cust_date ON fact_transactions(customer_id, order_date)")
print("Tables created!")

# 3. Load Dimension: Segments
segments = [
    (1, "Champions",         1, "VIP early access, referral rewards, zero heavy discounting"),
    (2, "Loyal Customers",   2, "Cross-sell bundles, loyalty points tier upgrade"),
    (3, "New / Promising",   3, "Onboarding drip, second-order incentive within 21 days"),
    (4, "Need Attention",    4, "Limited-time nudge on browsed/past categories"),
    (5, "At Risk",           5, "Win-back voucher + personal outreach before churn"),
    (6, "Hibernating",       6, "Low-cost automated reactivation campaign"),
    (7, "Refund / Zero-Net", 7, "Quality feedback survey; exclude from paid retargeting"),
]
cur.executemany("INSERT INTO dim_rfm_segment VALUES (:1, :2, :3, :4)", segments)

# 4. Load Dimension: Customers & Products
with open("data/processed/customers_clean.csv", encoding="utf-8") as f:
    cust_rows = list(csv.reader(f))[1:]
cur.executemany("""
    INSERT INTO dim_customer (customer_id, signup_date, city, region, city_tier, age_band, preferred_channel)
    VALUES (:1, TO_DATE(:2, 'YYYY-MM-DD'), :3, :4, :5, :6, :7)
""", cust_rows)
print(f"Loaded customers: {len(cust_rows)}")

with open("data/processed/products_clean.csv", encoding="utf-8") as f:
    prod_rows = list(csv.reader(f))[1:]
cur.executemany("""
    INSERT INTO dim_product (product_id, product_name, category, base_price)
    VALUES (:1, :2, :3, TO_NUMBER(:4))
""", prod_rows)
print(f"Loaded products: {len(prod_rows)}")

# 5. Load Fact: Transactions in batches of 2000
with open("data/processed/transactions_clean.csv", encoding="utf-8") as f:
    raw_txns = list(csv.reader(f))[1:]

txn_rows = [[idx] + r for idx, r in enumerate(raw_txns, start=1)]
batch_size = 2000
for i in range(0, len(txn_rows), batch_size):
    batch = txn_rows[i:i + batch_size]
    cur.executemany("""
        INSERT INTO fact_transactions (
            txn_sk, order_id, order_date, customer_id, product_id, quantity,
            unit_price, txn_type, channel, payment_mode, city, line_amount
        ) VALUES (
            :1, :2, TO_DATE(:3, 'YYYY-MM-DD'), :4, :5, TO_NUMBER(:6),
            TO_NUMBER(:7), :8, :9, :10, :11, TO_NUMBER(:12)
        )
    """, batch)
    print(f"Uploaded transactions: {min(i + batch_size, len(txn_rows))}/{len(txn_rows)}")

# 6. Create RFM NTILE(5) Views
cur.execute("""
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
JOIN dim_customer dc   ON seg.customer_id = dc.customer_id
""")

cur.execute("""
CREATE OR REPLACE VIEW vw_segment_summary AS
SELECT
    d.priority_rank,
    d.segment_name,
    NVL(COUNT(v.customer_id), 0) AS customer_count,
    NVL(SUM(v.monetary), 0) AS total_net_revenue,
    ROUND(NVL(AVG(v.recency_days), 0), 2) AS avg_recency_days
FROM dim_rfm_segment d
LEFT JOIN vw_customer_rfm_scores v ON d.segment_name = v.segment_name
GROUP BY d.priority_rank, d.segment_name
ORDER BY d.priority_rank
""")

conn.commit()

print("\n--- ORACLE SQL SEGMENT SUMMARY ---")
cur.execute("SELECT segment_name, customer_count, total_net_revenue, avg_recency_days FROM vw_segment_summary")
for row in cur.fetchall():
    print(f"{row[0]:20s} | Customers: {row[1]:4d} | Revenue: {row[2]:12.2f} | Avg Recency: {row[3]:6.2f}")

cur.close()
conn.close()