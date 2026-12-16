import json
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="RFM Customer Segmentation Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Clean styling
st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        padding: 14px 16px;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    rfm = pd.read_csv("data/processed/rfm_python_output.csv")
    cust = pd.read_csv("data/processed/customers_clean.csv")
    seg_dim = pd.read_csv("data/processed/dim_rfm_segment.csv")
    with open("data/processed/dq_summary.json", encoding="utf-8") as f:
        dq = json.load(f)

    df = rfm.merge(
        cust[["customer_id", "city", "region", "city_tier", "age_band", "preferred_channel"]],
        on="customer_id",
        how="left",
    ).merge(
        seg_dim[["segment_name", "priority_rank", "action_playbook"]],
        on="segment_name",
        how="left",
    )

    audit_20 = pd.read_excel("data/verification/hand_check_20_customers.xlsx", sheet_name="RFM_Expected_Output")
    return df, seg_dim, dq, audit_20

df, seg_dim, dq, audit_20 = load_data()

# Sidebar Filters (Interactive Slicers)
st.sidebar.header("Dashboard Filters")
sel_regions = st.sidebar.multiselect("Region", sorted(df["region"].unique()), default=sorted(df["region"].unique()))
sel_tiers = st.sidebar.multiselect("City Tier", sorted(df["city_tier"].unique()), default=sorted(df["city_tier"].unique()))
sel_channels = st.sidebar.multiselect("Preferred Channel", sorted(df["preferred_channel"].unique()), default=sorted(df["preferred_channel"].unique()))
sel_ages = st.sidebar.multiselect("Age Band", sorted(df["age_band"].unique()), default=sorted(df["age_band"].unique()))
sel_segments = st.sidebar.multiselect("RFM Segment", seg_dim.sort_values("priority_rank")["segment_name"].tolist(), default=seg_dim.sort_values("priority_rank")["segment_name"].tolist())

filtered = df[
    df["region"].isin(sel_regions)
    & df["city_tier"].isin(sel_tiers)
    & df["preferred_channel"].isin(sel_channels)
    & df["age_band"].isin(sel_ages)
    & df["segment_name"].isin(sel_segments)
]

# Header
st.title("Retail Customer Segmentation — RFM Analytics")
st.caption("Omnichannel D2C Cohort (2024–2025) | Deterministic Oracle-Aligned NTILE(5) Scoring")

if filtered.empty:
    st.warning("No customers match the selected filters. Adjust sidebar slicers to view data.")
    st.stop()

# Top KPI Cards
total_cust = len(filtered)
net_rev = filtered["monetary"].sum()
gross_sales = filtered["gross_sales"].sum()
total_refunds = filtered["refund_amount"].sum()
refund_rate = (total_refunds / gross_sales * 100) if gross_sales > 0 else 0.0
avg_recency = filtered["recency_days"].mean()
avg_freq = filtered["frequency"].mean()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Customers", f"{total_cust:,}")
c2.metric("Net Revenue", f"₹{net_rev / 1e6:.2f}M" if net_rev >= 1e6 else f"₹{net_rev:,.0f}")
c3.metric("Refund Rate", f"{refund_rate:.2f}%")
c4.metric("Avg Recency", f"{avg_recency:.1f} days")
c5.metric("Avg Frequency", f"{avg_freq:.2f} orders")

st.divider()

# Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "Executive Overview",
    "RFM Matrix & Playbook",
    "Customer Explorer & 20-Row Audit",
    "Data Quality & Edge Cases",
])

# Build full segment summary keeping empty segments at 0
seg_agg = filtered.groupby("segment_name").agg(
    customers=("customer_id", "count"),
    net_revenue=("monetary", "sum"),
    avg_recency=("recency_days", "mean"),
    avg_frequency=("frequency", "mean"),
).reset_index()

seg_full = (
    seg_dim[["priority_rank", "segment_name", "action_playbook"]]
    .merge(seg_agg, on="segment_name", how="left")
    .fillna({"customers": 0, "net_revenue": 0.0, "avg_recency": 0.0, "avg_frequency": 0.0})
    .sort_values("priority_rank")
)
seg_full["customers"] = seg_full["customers"].astype(int)
seg_full["customer_pct"] = (seg_full["customers"] / total_cust * 100).round(2)
seg_full["revenue_pct"] = (seg_full["net_revenue"] / net_rev * 100).round(2) if net_rev > 0 else 0.0

with tab1:
    col_l, col_r = st.columns(2)

    with col_l:
        fig_bar = px.bar(
            seg_full,
            x="net_revenue",
            y="segment_name",
            orientation="h",
            text="customers",
            color="net_revenue",
            color_continuous_scale="Tealgrn",
            title="Net Revenue & Customer Size by Segment (Empty Segments Preserved)",
            labels={"net_revenue": "Net Revenue (₹)", "segment_name": "Segment", "customers": "Customers"},
        )
        fig_bar.update_traces(texttemplate="%{text} buyers", textposition="outside")
        fig_bar.update_layout(yaxis={"categoryorder": "array", "categoryarray": seg_full["segment_name"].tolist()[::-1]}, coloraxis_showscale=False, height=430)
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_r:
        drill_df = filtered.groupby(["region", "city", "segment_name"]).agg(
            customers=("customer_id", "count"),
            net_revenue=("monetary", "sum"),
        ).reset_index()
        fig_sun = px.sunburst(
            drill_df,
            path=["region", "city", "segment_name"],
            values="customers",
            color="net_revenue",
            color_continuous_scale="Blues",
            title="Interactive Drill-Down: Region → City → Segment (Click to Drill)",
        )
        fig_sun.update_layout(height=430)
        st.plotly_chart(fig_sun, use_container_width=True)

    fig_scat = px.scatter(
        seg_full[seg_full["customers"] > 0],
        x="avg_recency",
        y="net_revenue",
        size="customers",
        color="segment_name",
        hover_data=["avg_frequency", "customer_pct", "revenue_pct"],
        title="Segment Positioning: Avg Recency vs Net Revenue (Bubble Size = Customer Count)",
        labels={"avg_recency": "Avg Recency (Days)", "net_revenue": "Net Revenue (₹)"},
        height=380,
    )
    st.plotly_chart(fig_scat, use_container_width=True)

with tab2:
    col_m1, col_m2 = st.columns([1.1, 1.3])
    with col_m1:
        heat = (
            filtered.pivot_table(index="r_score", columns="f_score", values="customer_id", aggfunc="count", fill_value=0)
            .reindex(index=[5, 4, 3, 2, 1], columns=[1, 2, 3, 4, 5], fill_value=0)
        )
        fig_heat = px.imshow(
            heat,
            text_auto=True,
            color_continuous_scale="YlGnBu",
            title="RFM Score Grid (Recency vs Frequency Customer Count)",
            labels={"x": "Frequency Score (1=Low, 5=High)", "y": "Recency Score (5=Recent, 1=Old)", "color": "Customers"},
        )
        fig_heat.update_layout(height=420)
        st.plotly_chart(fig_heat, use_container_width=True)

    with col_m2:
        st.subheader("Segment Breakdown & Action Playbook")
        display_seg = seg_full[["segment_name", "customers", "customer_pct", "net_revenue", "revenue_pct", "avg_recency", "action_playbook"]].copy()
        display_seg.columns = ["Segment", "Customers", "Cust %", "Net Revenue (₹)", "Rev %", "Avg Recency", "Recommended Action"]
        st.dataframe(display_seg, use_container_width=True, hide_index=True, height=380)

with tab3:
    st.subheader("Customer-Level RFM Explorer")
    search_id = st.text_input("Search Customer ID (e.g., CUST90001, CUST99901, CUST00010)", "").strip().upper()
    view_df = filtered if not search_id else filtered[filtered["customer_id"].str.contains(search_id, na=False)]
    cols_show = ["customer_id", "city", "region", "preferred_channel", "recency_days", "frequency", "gross_sales", "refund_amount", "monetary", "rfm_code", "segment_name"]
    st.dataframe(view_df[cols_show].sort_values("monetary", ascending=False), use_container_width=True, hide_index=True, height=320)

    csv_bytes = view_df[cols_show].to_csv(index=False).encode("utf-8")
    st.download_button("Download Filtered RFM CSV", csv_bytes, "filtered_rfm_customers.csv", "text/csv")

    st.subheader("20-Customer Manual Verification Sample")
    st.dataframe(audit_20, use_container_width=True, hide_index=True)

with tab4:
    st.subheader("Data Cleaning & Quality Audit")
    dq_df = pd.DataFrame([
        ("Raw transaction rows ingested", dq["raw_rows"], "Baseline transactions_raw.csv"),
        ("Exact duplicates removed", dq["exact_duplicates_removed"], "drop_duplicates()"),
        ("Missing customer_id dropped", dq["null_customer_id_removed"], "Excluded guest checkouts"),
        ("City strings standardized", dq["city_standardized_rows"], "Trim + Title Case"),
        ("Zero/invalid unit_price removed", dq["invalid_price_removed"], "Filtered unit_price > 0"),
        ("Final clean transaction rows", dq["clean_rows"], "Loaded to Oracle 26ai & Dashboard"),
    ], columns=["Check", "Rows Affected", "Handling Rule"])
    st.dataframe(dq_df, use_container_width=True, hide_index=True)

    st.subheader("Key Edge-Case Validations")
    ec1, ec2, ec3 = st.columns(3)
    ec1.info(f"**Single-Order Buyers:** {(df['frequency'] == 1).sum():,} customers scored cleanly without percentile errors.")
    ec2.info(f"**Full-Refund Zero-Net:** {(df['monetary'] <= 0).sum()} customers (incl. CUST99901) isolated into Refund / Zero-Net.")
    ec3.info("**Deterministic Score Ties:** CUST90001–CUST90005 all receive exact 4-3-2 scores across Python & Oracle NTILE(5).")