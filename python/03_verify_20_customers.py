import os
import pandas as pd

os.makedirs("data/verification", exist_ok=True)

df_clean = pd.read_csv("data/processed/transactions_clean.csv")
df_rfm = pd.read_csv("data/processed/rfm_python_output.csv")

# Edge-case customers + random sample = total 20 customers
edge_ids = ["CUST90001", "CUST90002", "CUST99901"]
one_order_ids = df_rfm[df_rfm["frequency"] == 1]["customer_id"].head(4).tolist()
refund_ids = df_rfm[df_rfm["refund_amount"] > 0]["customer_id"].head(4).tolist()

chosen = list(dict.fromkeys(edge_ids + one_order_ids + refund_ids))
remaining_needed = 20 - len(chosen)
other_ids = df_rfm[~df_rfm["customer_id"].isin(chosen)]["customer_id"].sample(
    remaining_needed, random_state=77
).tolist()

sample_20_ids = (chosen + other_ids)[:20]

sample_rfm = df_rfm[df_rfm["customer_id"].isin(sample_20_ids)].sort_values("customer_id")
sample_txns = df_clean[df_clean["customer_id"].isin(sample_20_ids)].sort_values(["customer_id", "order_date"])

with pd.ExcelWriter("data/verification/hand_check_20_customers.xlsx", engine="openpyxl") as writer:
    sample_rfm.to_excel(writer, sheet_name="RFM_Expected_Output", index=False)
    sample_txns.to_excel(writer, sheet_name="Underlying_Transactions", index=False)

print("Saved: data/verification/hand_check_20_customers.xlsx")
print(sample_rfm[["customer_id", "recency_days", "frequency", "monetary", "r_score", "f_score", "m_score", "segment_name"]].to_string(index=False))