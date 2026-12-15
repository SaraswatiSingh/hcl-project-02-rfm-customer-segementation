import os
import json
import pandas as pd

os.makedirs("data/processed", exist_ok=True)
SNAPSHOT_DATE = pd.Timestamp("2026-01-01")

df_cust = pd.read_csv("data/raw/customers_raw.csv")
df_prod = pd.read_csv("data/raw/products_raw.csv")
df_raw = pd.read_csv("data/raw/transactions_raw.csv")

dq_stats = {"raw_rows": len(df_raw)}

# 1. Remove exact duplicates
before = len(df_raw)
df = df_raw.drop_duplicates().copy()
dq_stats["exact_duplicates_removed"] = int(before - len(df))

# 2. Remove NULL customer_id (guest checkouts)
before = len(df)
df = df.dropna(subset=["customer_id"]).copy()
dq_stats["null_customer_id_removed"] = int(before - len(df))

# 3. Standardize city names (trim spaces & Title Case)
dirty_cities = (df["city"] != df["city"].str.strip().str.title()).sum()
df["city"] = df["city"].str.strip().str.title()
dq_stats["city_standardized_rows"] = int(dirty_cities)

# 4. Remove zero or invalid unit_price rows
before = len(df)
df = df[df["unit_price"] > 0].copy()
dq_stats["invalid_price_removed"] = int(before - len(df))

# 5. Parse dates & compute line_amount
df["order_date"] = pd.to_datetime(df["order_date"])
df["line_amount"] = (df["quantity"] * df["unit_price"]).round(2)

# Save clean files for Oracle & Power BI
df_export = df.copy()
df_export["order_date"] = df_export["order_date"].dt.strftime("%Y-%m-%d")
df_export.to_csv("data/processed/transactions_clean.csv", index=False)
df_cust.to_csv("data/processed/customers_clean.csv", index=False)
df_prod.to_csv("data/processed/products_clean.csv", index=False)

dq_stats["clean_rows"] = len(df)

# 6. Compute RFM metrics
sales_only = df[df["txn_type"] == "SALE"]

rec_freq = sales_only.groupby("customer_id").agg(
    last_purchase_date=("order_date", "max"),
    frequency=("order_id", "nunique")
).reset_index()

net_rev = df.groupby("customer_id").agg(
    monetary=("line_amount", "sum"),
    gross_sales=("line_amount", lambda s: s[s > 0].sum()),
    refund_amount=("line_amount", lambda s: abs(s[s < 0].sum())),
    total_lines=("order_id", "count")
).reset_index()

rfm = df_cust[["customer_id"]].merge(rec_freq, on="customer_id", how="inner").merge(net_rev, on="customer_id", how="inner")
rfm["recency_days"] = (SNAPSHOT_DATE - rfm["last_purchase_date"]).dt.days
rfm["monetary"] = rfm["monetary"].round(2)

# 7. Exact Oracle NTILE(5) equivalent with deterministic tie-breaker (customer_id)
def oracle_ntile(df_in, col, ascending=True, n=5):
    ordered = df_in.sort_values(by=[col, "customer_id"], ascending=[ascending, True]).reset_index()
    total = len(ordered)
    q, r = divmod(total, n)
    buckets = []
    for b in range(1, n + 1):
        size = q + (1 if b <= r else 0)
        buckets.extend([b] * size)
    ordered["score"] = buckets
    return ordered.set_index("index")["score"]

rfm["r_score"] = oracle_ntile(rfm, "recency_days", ascending=False, n=5)
rfm["f_score"] = oracle_ntile(rfm, "frequency", ascending=True, n=5)
rfm["m_score"] = oracle_ntile(rfm, "monetary", ascending=True, n=5)
rfm["rfm_code"] = rfm["r_score"].astype(str) + rfm["f_score"].astype(str) + rfm["m_score"].astype(str)

# 8. Segment assignment
def assign_segment(row):
    r, f, m = row["r_score"], row["f_score"], row["m_score"]
    if row["monetary"] <= 0:
        return "Refund / Zero-Net"
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    elif r >= 3 and f >= 3 and m >= 3:
        return "Loyal Customers"
    elif r >= 4 and f <= 2:
        return "New / Promising"
    elif r <= 2 and f >= 3:
        return "At Risk"
    elif r <= 2 and f <= 2:
        return "Hibernating"
    else:
        return "Need Attention"

rfm["segment_name"] = rfm.apply(assign_segment, axis=1)

rfm_export = rfm.copy()
rfm_export["last_purchase_date"] = rfm_export["last_purchase_date"].dt.strftime("%Y-%m-%d")
rfm_export.to_csv("data/processed/rfm_python_output.csv", index=False)

with open("data/processed/dq_summary.json", "w") as f:
    json.dump(dq_stats, f, indent=2)

print("Data Quality Summary:", dq_stats)
print("\nTotal Scored Customers:", len(rfm))
print("\nSegment Breakdown:")
print(rfm.groupby("segment_name").agg(
    customers=("customer_id", "count"),
    total_revenue=("monetary", "sum"),
    avg_recency=("recency_days", "mean")
).round(2))