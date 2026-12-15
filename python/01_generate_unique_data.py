import os
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

SEED = 4219
random.seed(SEED)
np.random.seed(SEED)

os.makedirs("data/raw", exist_ok=True)

REF_START = datetime(2024, 1, 1)
REF_END = datetime(2025, 12, 31)

CITIES = [
    ("Bengaluru", "South", "Tier-1"),
    ("Mumbai", "West", "Tier-1"),
    ("Delhi", "North", "Tier-1"),
    ("Hyderabad", "South", "Tier-1"),
    ("Pune", "West", "Tier-1"),
    ("Jaipur", "North", "Tier-2"),
    ("Ahmedabad", "West", "Tier-2"),
    ("Kochi", "South", "Tier-2"),
    ("Lucknow", "North", "Tier-2"),
    ("Indore", "Central", "Tier-2"),
]

PRODUCTS = [
    ("P101", "Handloom Cotton Kurta", "Apparel", 1499),
    ("P102", "Brass Desk Lamp", "Home Decor", 2299),
    ("P103", "Leather Laptop Sleeve", "Accessories", 1899),
    ("P104", "Ceramic Tea Set", "Kitchen", 1299),
    ("P105", "Organic Skincare Kit", "Personal Care", 999),
    ("P106", "Woolen Throw Blanket", "Home Decor", 2799),
    ("P107", "Bamboo Travel Bottle", "Accessories", 699),
    ("P108", "Block-Print Bedsheet", "Home Decor", 1999),
    ("P109", "Linen Formal Shirt", "Apparel", 2199),
    ("P110", "Artisan Coffee Pack", "Gourmet", 549),
]

CHANNELS = ["Web", "Mobile App", "Flagship Store"]
PAY_MODES = ["UPI", "Credit Card", "Debit Card", "COD", "NetBanking"]

# 1. Customers Table (2,600 customers)
customers = []
for i in range(1, 2601):
    cid = f"CUST{i:05d}"
    city, region, tier = random.choice(CITIES)
    signup_date = REF_START + timedelta(days=random.randint(0, 500))
    age_band = random.choices(
        ["18-24", "25-34", "35-44", "45-54", "55+"],
        weights=[0.18, 0.40, 0.25, 0.12, 0.05]
    )[0]
    customers.append({
        "customer_id": cid,
        "signup_date": signup_date.strftime("%Y-%m-%d"),
        "city": city,
        "region": region,
        "city_tier": tier,
        "age_band": age_band,
        "preferred_channel": random.choice(CHANNELS)
    })

df_cust = pd.DataFrame(customers)
df_prod = pd.DataFrame(PRODUCTS, columns=["product_id", "product_name", "category", "base_price"])

# 2. Transactions Table
rows = []
order_seq = 100001

for _, cust in df_cust.iterrows():
    cid = cust["customer_id"]
    signup_dt = datetime.strptime(cust["signup_date"], "%Y-%m-%d")
    max_days = max((REF_END - signup_dt).days, 5)

    archetype = np.random.choice(
        ["one_timer", "loyal_high", "regular", "at_risk", "hibernating"],
        p=[0.26, 0.15, 0.27, 0.17, 0.15]
    )

    if archetype == "one_timer":
        n_orders = 1
    elif archetype == "loyal_high":
        n_orders = random.randint(6, 14)
    elif archetype in ("regular", "at_risk"):
        n_orders = random.randint(2, 5)
    else:
        n_orders = random.randint(1, 2)

    for _ in range(n_orders):
        if archetype == "loyal_high":
            o_date = REF_END - timedelta(days=random.randint(0, min(60, max_days)))
        elif archetype in ("at_risk", "hibernating"):
            low = min(180, max_days)
            o_date = REF_END - timedelta(days=random.randint(low, max_days))
        else:
            o_date = signup_dt + timedelta(days=random.randint(0, max_days))

        order_id = f"ORD{order_seq}"
        order_seq += 1
        channel = random.choices([cust["preferred_channel"], random.choice(CHANNELS)], [0.75, 0.25])[0]
        pay_mode = random.choice(PAY_MODES)

        n_items = random.choices([1, 2, 3], weights=[0.55, 0.30, 0.15])[0]
        for pid, pname, cat, price in random.sample(PRODUCTS, n_items):
            qty = random.choices([1, 2, 3], weights=[0.75, 0.18, 0.07])[0]
            discount_pct = random.choice([0, 0, 0, 5, 10, 15])
            unit_price = round(price * (1 - discount_pct / 100.0), 2)

            rows.append({
                "order_id": order_id,
                "order_date": o_date.strftime("%Y-%m-%d"),
                "customer_id": cid,
                "product_id": pid,
                "quantity": qty,
                "unit_price": unit_price,
                "txn_type": "SALE",
                "channel": channel,
                "payment_mode": pay_mode,
                "city": cust["city"]
            })

            # ~7% Refund lines
            if random.random() < 0.07:
                ret_date = min(o_date + timedelta(days=random.randint(2, 14)), REF_END)
                ret_qty = -qty if random.random() < 0.8 else -1
                rows.append({
                    "order_id": f"{order_id}-R",
                    "order_date": ret_date.strftime("%Y-%m-%d"),
                    "customer_id": cid,
                    "product_id": pid,
                    "quantity": ret_qty,
                    "unit_price": unit_price,
                    "txn_type": "REFUND",
                    "channel": channel,
                    "payment_mode": pay_mode,
                    "city": cust["city"]
                })

# 3. Special Test Cases (Tied scores + Full Refund customer)
extra_customers = []
for t in range(1, 6):
    cid = f"CUST9{t:04d}"
    extra_customers.append({
        "customer_id": cid, "signup_date": "2024-06-01", "city": "Pune",
        "region": "West", "city_tier": "Tier-1", "age_band": "25-34", "preferred_channel": "Web"
    })
    for m in range(2):
        order_seq += 1
        rows.append({
            "order_id": f"ORD{order_seq}",
            "order_date": "2025-11-15" if m == 0 else "2025-10-10",
            "customer_id": cid, "product_id": "P101", "quantity": 1,
            "unit_price": 1499.0, "txn_type": "SALE", "channel": "Web",
            "payment_mode": "UPI", "city": "Pune"
        })

extra_customers.append({
    "customer_id": "CUST99901", "signup_date": "2025-01-10", "city": "Mumbai",
    "region": "West", "city_tier": "Tier-1", "age_band": "25-34", "preferred_channel": "Mobile App"
})
rows.append({
    "order_id": "ORD99901", "order_date": "2025-12-01", "customer_id": "CUST99901",
    "product_id": "P102", "quantity": 1, "unit_price": 2299.0, "txn_type": "SALE",
    "channel": "Mobile App", "payment_mode": "Credit Card", "city": "Mumbai"
})
rows.append({
    "order_id": "ORD99901-R", "order_date": "2025-12-05", "customer_id": "CUST99901",
    "product_id": "P102", "quantity": -1, "unit_price": 2299.0, "txn_type": "REFUND",
    "channel": "Mobile App", "payment_mode": "Credit Card", "city": "Mumbai"
})

df_cust = pd.concat([df_cust, pd.DataFrame(extra_customers)], ignore_index=True)
df_txns = pd.DataFrame(rows)

# 4. Dirty Data for Data-Quality Report (Duplicates, Nulls, Messy Cities, Zero Price)
df_txns = pd.concat([df_txns, df_txns.sample(45, random_state=SEED)], ignore_index=True)
df_txns.loc[df_txns.sample(60, random_state=SEED + 1).index, "customer_id"] = np.nan
dirty_city_idx = df_txns.sample(80, random_state=SEED + 2).index
df_txns.loc[dirty_city_idx, "city"] = df_txns.loc[dirty_city_idx, "city"].str.lower() + " "
df_txns.loc[df_txns.sample(15, random_state=SEED + 3).index, "unit_price"] = 0.0

df_txns = df_txns.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

df_cust.to_csv("data/raw/customers_raw.csv", index=False)
df_prod.to_csv("data/raw/products_raw.csv", index=False)
df_txns.to_csv("data/raw/transactions_raw.csv", index=False)

print(f"Generated Customers: {len(df_cust)}")
print(f"Generated Products: {len(df_prod)}")
print(f"Generated Raw Transactions: {len(df_txns)}")