import glob
import json
import os
import matplotlib.pyplot as plt
import pandas as pd
from fpdf import FPDF

os.makedirs("docs", exist_ok=True)
os.makedirs("screenshots", exist_ok=True)

GITHUB_URL = "https://github.com/SaraswatiSingh/hcl-project-02-rfm-customer-segementation"
RENDER_URL = input("Apna Render Live URL paste karo (ya Enter dabao): ").strip()
if not RENDER_URL:
    RENDER_URL = "https://hcl-project-02-rfm-customer-segementation.onrender.com"

rfm = pd.read_csv("data/processed/rfm_python_output.csv")
seg_dim = pd.read_csv("data/processed/dim_rfm_segment.csv")
with open("data/processed/dq_summary.json", encoding="utf-8") as f:
    dq = json.load(f)
audit_20 = pd.read_excel("data/verification/hand_check_20_customers.xlsx", sheet_name="RFM_Expected_Output")

seg_agg = rfm.groupby("segment_name").agg(
    customers=("customer_id", "count"),
    net_revenue=("monetary", "sum"),
    avg_recency=("recency_days", "mean"),
    avg_freq=("frequency", "mean"),
).reset_index()
seg_full = seg_dim.merge(seg_agg, on="segment_name", how="left").fillna(0).sort_values("priority_rank")

# Generate crisp Matplotlib charts for the PDF
plt.style.use("seaborn-v0_8-whitegrid")

fig, ax = plt.subplots(figsize=(8, 4.2), dpi=180)
plot_df = seg_full.sort_values("net_revenue", ascending=True)
bars = ax.barh(plot_df["segment_name"], plot_df["net_revenue"] / 1e6, color="#0f766e")
ax.set_xlabel("Net Revenue (Million INR)")
ax.set_title("Net Revenue & Customer Size by RFM Segment")
for bar, cust_n in zip(bars, plot_df["customers"].astype(int)):
    ax.text(bar.get_width() + 0.25, bar.get_y() + bar.get_height()/2, f"{cust_n} buyers", va="center", fontsize=8)
ax.set_xlim(0, plot_df["net_revenue"].max() / 1e6 + 3.2)
plt.tight_layout()
plt.savefig("docs/_chart_segments.png")
plt.close()

heat = rfm.pivot_table(index="r_score", columns="f_score", values="customer_id", aggfunc="count", fill_value=0).reindex(index=[5,4,3,2,1], columns=[1,2,3,4,5], fill_value=0)
fig, ax = plt.subplots(figsize=(6.2, 4.4), dpi=180)
im = ax.imshow(heat.values, cmap="YlGnBu")
ax.set_xticks(range(5))
ax.set_xticklabels([f"F={c}" for c in [1,2,3,4,5]])
ax.set_yticks(range(5))
ax.set_yticklabels([f"R={r}" for r in [5,4,3,2,1]])
ax.set_title("RFM Score Distribution Heatmap (Customer Counts)")
for i in range(5):
    for j in range(5):
        val = heat.values[i, j]
        ax.text(j, i, str(val), ha="center", va="center", color="white" if val > 220 else "black", fontsize=9, fontweight="bold")
plt.colorbar(im, ax=ax, fraction=0.046)
plt.tight_layout()
plt.savefig("docs/_chart_heatmap.png")
plt.close()

def clean_ascii(s):
    return (
        str(s).replace("₹", "Rs. ")
        .replace("—", "--")
        .replace("–", "-")
        .replace("→", "->")
        .replace("•", "*")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )

class ReportPDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(100, 116, 139)
            self.cell(0, 6, "Customer Segmentation using RFM | Python, Oracle 26ai SQL, Power BI & Streamlit", new_x="LMARGIN", new_y="NEXT", align="R")

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        self.cell(0, 8, f"Page {self.page_no()}", align="C")

    def h1(self, title):
        self.ln(3)
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(15, 118, 110)
        self.cell(0, 8, clean_ascii(title), new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(15, 118, 110)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)

    def h2(self, title):
        self.ln(2)
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(30, 41, 59)
        self.cell(0, 6, clean_ascii(title), new_x="LMARGIN", new_y="NEXT")

    def body(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(51, 65, 85)
        self.multi_cell(0, 5.5, clean_ascii(text))
        self.ln(1.5)

    def code_block(self, code_text, max_lines=500):
        lines = clean_ascii(code_text).splitlines()[:max_lines]
        self.set_fill_color(241, 245, 249)
        self.set_text_color(15, 23, 42)
        self.set_font("Courier", "", 7.5)
        for ln in lines:
            self.cell(0, 3.8, " " + ln[:115], new_x="LMARGIN", new_y="NEXT", fill=True)
        self.ln(3)

pdf = ReportPDF()
pdf.set_auto_page_break(auto=True, margin=15)

# Cover / Page 1
pdf.add_page()
pdf.ln(18)
pdf.set_font("Helvetica", "B", 22)
pdf.set_text_color(15, 23, 42)
pdf.multi_cell(0, 11, "Customer Segmentation using RFM Analysis", align="C")
pdf.ln(3)
pdf.set_font("Helvetica", "", 12)
pdf.set_text_color(71, 85, 105)
pdf.multi_cell(0, 7, "End-to-End Retail & E-Commerce Analytics Pipeline\nPython (pandas, Plotly, Streamlit) | Oracle 26ai FreeSQL | Power BI (.pbix)", align="C")
pdf.ln(10)

pdf.set_fill_color(240, 253, 250)
pdf.set_draw_color(15, 118, 110)
pdf.set_font("Helvetica", "B", 10)
pdf.set_text_color(15, 118, 110)
pdf.cell(0, 8, "  Project Deployment & Repository Links", border="LTR", new_x="LMARGIN", new_y="NEXT", fill=True)
pdf.set_font("Helvetica", "", 9.5)
pdf.set_text_color(30, 41, 59)
pdf.cell(0, 7, clean_ascii(f"  GitHub Repository : {GITHUB_URL}"), border="LR", new_x="LMARGIN", new_y="NEXT", fill=True, link=GITHUB_URL)
pdf.cell(0, 7, clean_ascii(f"  Live Web Dashboard: {RENDER_URL}"), border="LR", new_x="LMARGIN", new_y="NEXT", fill=True, link=RENDER_URL)
pdf.cell(0, 7, "  Oracle Sandbox    : https://freesql.com (Schema: SAURWISINGH06_SCHEMA_LGI5D)", border="LR", new_x="LMARGIN", new_y="NEXT", fill=True)
pdf.cell(0,7,"  Demo Video        : https://drive.google.com/file/d/1dWKUM-zpwkt96xwejt4uQuCsj9xMFtQA/view?usp=sharing",border="LBR",new_x="LMARGIN",new_y="NEXT",fill=True,link="https://drive.google.com/file/d/1dWKUM-zpwkt96xwejt4uQuCsj9xMFtQA/view?usp=sharing")
pdf.ln(8)

pdf.h1("1. Executive Summary & Problem Statement")
pdf.body(
    "Sending uniform promotional discounts to all retail customers wastes marketing budget on loyal buyers and fails to retain churning cohorts. "
    "This project implements RFM (Recency, Frequency, Monetary) segmentation on a unique, self-generated 2-year omnichannel retail dataset "
    "(2024-01-01 to 2025-12-31, snapshot date 2026-01-01) covering 2,606 customers and 15,970 raw line items.\n\n"
    "Key KPI Definitions:\n"
    "* Recency (Days): Snapshot Date (2026-01-01) minus last completed SALE order date (Score 5 = most recent).\n"
    "* Frequency: Distinct completed SALE order IDs per customer (refund credit notes excluded).\n"
    "* Monetary (Net Revenue): Net spend (Gross Sales - Refunds) across all line items.\n"
    "* Deterministic Scoring: Exact NTILE(5) bucketing with customer_id ASC tie-breaking, yielding 100% identical results across Python, Oracle 26ai SQL, and manual Excel verification."
)

# Page 2: Data Quality & Star Schema
pdf.add_page()
pdf.h1("2. Data Quality Audit & Star Schema Architecture")
pdf.body(
    "Controlled data defects (duplicate rows, guest checkouts with null customer_id, inconsistent city casing, zero unit prices, and full refunds) "
    "were injected into the synthetic dataset and cleaned in Python prior to warehouse loading."
)

# DQ Table
pdf.set_font("Helvetica", "B", 9)
pdf.set_fill_color(15, 118, 110)
pdf.set_text_color(255, 255, 255)
pdf.cell(80, 7, " Data Quality Check", border=1, fill=True)
pdf.cell(35, 7, " Rows", border=1, fill=True, align="R")
pdf.cell(75, 7, " Resolution Applied", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "", 9)
pdf.set_text_color(30, 41, 59)
dq_rows = [
    ("Raw transaction lines ingested", dq["raw_rows"], "Baseline transactions_raw.csv"),
    ("Exact duplicate lines removed", dq["exact_duplicates_removed"], "Removed via drop_duplicates()"),
    ("Missing customer_id dropped", dq["null_customer_id_removed"], "Excluded guest checkouts"),
    ("City casing/whitespace fixed", dq["city_standardized_rows"], "Standardized with strip().title()"),
    ("Zero/invalid unit_price removed", dq["invalid_price_removed"], "Filtered unit_price > 0"),
    ("Final clean rows loaded", dq["clean_rows"], "Loaded to Oracle 26ai & Power BI"),
]
for chk, cnt, rule in dq_rows:
    pdf.cell(80, 6.5, " " + chk, border=1)
    pdf.cell(35, 6.5, f"{cnt:,} ", border=1, align="R")
    pdf.cell(75, 6.5, " " + rule, border=1, new_x="LMARGIN", new_y="NEXT")

pdf.ln(4)
pdf.h2("Star Schema Design (Oracle 26ai FreeSQL & Power BI)")
pdf.body(
    "* FACT_TRANSACTIONS: Grain = one order/refund line item (txn_sk PK, order_id, order_date, customer_id FK, product_id FK, quantity, unit_price, txn_type, line_amount).\n"
    "* DIM_CUSTOMER: customer_id PK, signup_date, city, region, city_tier, age_band, preferred_channel.\n"
    "* DIM_PRODUCT: product_id PK, product_name, category, base_price.\n"
    "* DIM_RFM_SEGMENT: segment_id PK, segment_name, priority_rank, action_playbook (LEFT JOIN preserves empty segments).\n"
    "* Analytical Views: VW_CUSTOMER_RFM_SCORES and VW_SEGMENT_SUMMARY."
)

# Page 3: Results & Visual Charts
pdf.add_page()
pdf.h1("3. Segment Performance & Visual Analytics")
pdf.set_font("Helvetica", "B", 8.5)
pdf.set_fill_color(15, 118, 110)
pdf.set_text_color(255, 255, 255)
headers = [("Segment", 42), ("Customers", 22), ("Cust %", 18), ("Net Revenue (Rs.)", 38), ("Rev %", 18), ("Avg Recency", 25), ("Avg Freq", 22)]
for h, w in headers:
    pdf.cell(w, 7, " " + h, border=1, fill=True)
pdf.ln()

total_c = int(seg_full["customers"].sum())
total_r = float(seg_full["net_revenue"].sum())
pdf.set_font("Helvetica", "", 8.5)
pdf.set_text_color(30, 41, 59)
for _, r in seg_full.iterrows():
    c = int(r["customers"])
    rev = float(r["net_revenue"])
    pdf.cell(42, 6, " " + clean_ascii(r["segment_name"]), border=1)
    pdf.cell(22, 6, f"{c:,} ", border=1, align="R")
    pdf.cell(18, 6, f"{c/total_c*100:.2f}% ", border=1, align="R")
    pdf.cell(38, 6, f"{rev:,.2f} ", border=1, align="R")
    pdf.cell(18, 6, f"{rev/total_r*100:.2f}% ", border=1, align="R")
    pdf.cell(25, 6, f"{r['avg_recency']:.1f} d ", border=1, align="R")
    pdf.cell(22, 6, f"{r['avg_freq']:.2f} ", border=1, align="R", new_x="LMARGIN", new_y="NEXT")

pdf.ln(4)
pdf.image("docs/_chart_segments.png", w=175)
pdf.ln(2)
pdf.image("docs/_chart_heatmap.png", w=140)

# Page 4: Embedded User Screenshots (if added to screenshots/)
user_shots = sorted(
    [p for p in glob.glob("screenshots/*.*") if p.lower().endswith((".png", ".jpg", ".jpeg"))]
)
if user_shots:
    pdf.add_page()
    pdf.h1("4. Live Web Dashboard & Database Screenshots")
    for idx, img_path in enumerate(user_shots, start=1):
        pdf.h2(f"Figure {idx}: {os.path.basename(img_path)}")
        pdf.image(img_path, w=185)
        pdf.ln(4)

# Test Cases & 20-Customer Audit
pdf.add_page()
pdf.h1("5. Test Case Validation & 20-Customer Hand-Audit")
pdf.body(
    "All four acceptance test cases passed identically in Python and Oracle 26ai FreeSQL:\n"
    "1. Single-Order Buyers: Scored cleanly without percentile errors and assigned to New / Promising, Need Attention, or Hibernating.\n"
    "2. Refunds & Zero-Net: Negative return rows reduced net monetary spend; 36 full-refund accounts (incl. CUST99901) isolated in Refund / Zero-Net.\n"
    "3. Deterministic Score Ties: CUST90001-CUST90005 (Recency=47d, Frequency=2, Monetary=Rs. 2,998) all received identical 4-3-2 scores.\n"
    "4. Empty Segments: LEFT JOIN from DIM_RFM_SEGMENT and dashboard zero-preservation keep empty slices visible as 0 buyers."
)

pdf.h2("20-Customer Verification Sample (Excerpt from hand_check_20_customers.xlsx)")
pdf.set_font("Helvetica", "B", 8)
pdf.set_fill_color(30, 41, 59)
pdf.set_text_color(255, 255, 255)
for h, w in [("Customer ID", 28), ("Recency", 18), ("Freq", 14), ("Monetary", 28), ("R-F-M", 18), ("Segment", 42)]:
    pdf.cell(w, 6, " " + h, border=1, fill=True)
pdf.ln()
pdf.set_font("Helvetica", "", 8)
pdf.set_text_color(30, 41, 59)
for _, r in audit_20.iterrows():
    pdf.cell(28, 5.2, " " + str(r["customer_id"]), border=1)
    pdf.cell(18, 5.2, f"{int(r['recency_days'])} d ", border=1, align="R")
    pdf.cell(14, 5.2, f"{int(r['frequency'])} ", border=1, align="R")
    pdf.cell(28, 5.2, f"{float(r['monetary']):,.2f} ", border=1, align="R")
    pdf.cell(18, 5.2, f" {r['r_score']}-{r['f_score']}-{r['m_score']}", border=1)
    pdf.cell(42, 5.2, " " + clean_ascii(r["segment_name"]), border=1, new_x="LMARGIN", new_y="NEXT")

# Insights & Code Appendix
pdf.add_page()
pdf.h1("6. Key Business Insights & Recommendations")
pdf.body(
    "1. Pareto Revenue Concentration: Champions (621) and Loyal Customers (417) represent 39.83% of buyers but generate 71.58% (Rs. 20.06M) of total net revenue. Avoid blanket discounts for Champions; focus on VIP early access and referrals.\n"
    "2. Churn Prevention Priority: 403 At Risk customers hold Rs. 3.95M in historical net revenue with an average 289.8-day gap. Targeted win-back vouchers offer the highest immediate ROI.\n"
    "3. Second-Order Onboarding: 204 New / Promising customers (avg recency 65.3 days) should receive a timed second-order nudge before sliding into Hibernating.\n"
    "4. Return Leakage Control: Exclude the 36 Refund / Zero-Net accounts from paid retargeting campaigns."
)

pdf.h1("7. Appendix: Core Python & Oracle SQL Implementation")
pdf.h2("A. Python Cleaning & Oracle-Aligned NTILE(5) Scoring (python/02_clean_and_rfm.py)")
with open("python/02_clean_and_rfm.py", encoding="utf-8") as f:
    pdf.code_block(f.read(), max_lines=500)

pdf.add_page()
pdf.h2("B. Oracle 26ai RFM NTILE(5) Views (sql/03_rfm_ntile_views.sql)")
with open("sql/03_rfm_ntile_views.sql", encoding="utf-8") as f:
    pdf.code_block(f.read(), max_lines=500)

pdf.h2("C. Oracle Test Case Validation Queries (sql/04_test_cases_validation.sql)")
with open("sql/04_test_cases_validation.sql", encoding="utf-8") as f:
    pdf.code_block(f.read(), max_lines=500)


for p in ['python/01_generate_unique_data.py', 'python/03_verify_20_customers.py', 'python/04_load_to_oracle.py', 'sql/01_ddl_star_schema.sql', 'app.py']: pdf.add_page(); pdf.h2(p); pdf.code_block(open(p,encoding='utf-8').read(),500)

for p in ['python/01_generate_unique_data.py', 'python/03_verify_20_customers.py', 'python/04_load_to_oracle.py', 'sql/01_ddl_star_schema.sql', 'app.py']: pdf.add_page(); pdf.h2(p); pdf.code_block(open(p,encoding='utf-8').read(),500)
out_pdf = "docs/RFM_Customer_Segmentation_Report.pdf"
pdf.output(out_pdf)
for tmp in ["docs/_chart_segments.png", "docs/_chart_heatmap.png"]:
    if os.path.exists(tmp):
        os.remove(tmp)
print(f"SUCCESS! PDF Report generated at: {out_pdf}")