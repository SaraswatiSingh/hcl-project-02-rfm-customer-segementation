-- Clean up old tables if re-running
BEGIN EXECUTE IMMEDIATE 'DROP VIEW vw_segment_summary'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP VIEW vw_customer_rfm_scores'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE fact_transactions CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_customer CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_product CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_rfm_segment CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

CREATE TABLE dim_customer (
    customer_id       VARCHAR2(20)  PRIMARY KEY,
    signup_date       DATE          NOT NULL,
    city              VARCHAR2(50)  NOT NULL,
    region            VARCHAR2(30)  NOT NULL,
    city_tier         VARCHAR2(20)  NOT NULL,
    age_band          VARCHAR2(15)  NOT NULL,
    preferred_channel VARCHAR2(30)  NOT NULL
);

CREATE TABLE dim_product (
    product_id   VARCHAR2(20)  PRIMARY KEY,
    product_name VARCHAR2(100) NOT NULL,
    category     VARCHAR2(50)  NOT NULL,
    base_price   NUMBER(10, 2) NOT NULL
);

CREATE TABLE dim_rfm_segment (
    segment_id      NUMBER(2)     PRIMARY KEY,
    segment_name    VARCHAR2(40)  NOT NULL UNIQUE,
    priority_rank   NUMBER(2)     NOT NULL,
    action_playbook VARCHAR2(200) NOT NULL
);

INSERT INTO dim_rfm_segment VALUES (1, 'Champions',         1, 'VIP early access, referral rewards, zero heavy discounting');
INSERT INTO dim_rfm_segment VALUES (2, 'Loyal Customers',   2, 'Cross-sell bundles, loyalty points tier upgrade');
INSERT INTO dim_rfm_segment VALUES (3, 'New / Promising',   3, 'Onboarding drip, second-order incentive within 21 days');
INSERT INTO dim_rfm_segment VALUES (4, 'Need Attention',    4, 'Limited-time nudge on browsed/past categories');
INSERT INTO dim_rfm_segment VALUES (5, 'At Risk',           5, 'Win-back voucher + personal outreach before churn');
INSERT INTO dim_rfm_segment VALUES (6, 'Hibernating',       6, 'Low-cost automated reactivation campaign');
INSERT INTO dim_rfm_segment VALUES (7, 'Refund / Zero-Net', 7, 'Quality feedback survey; exclude from paid retargeting');
COMMIT;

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
);

CREATE INDEX idx_fact_cust_date ON fact_transactions(customer_id, order_date);