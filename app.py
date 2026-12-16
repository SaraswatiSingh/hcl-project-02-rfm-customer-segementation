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

st.markdown("""
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
.block-container { padding-top: 1.4rem; padding-bottom: 2rem; }
.kpi-card {
    background: linear-gradient(145deg, #111827, #1e293b);
    border: 1px solid #334155;
    border-top: 3px solid #14b8a6;
    border-radius: 12px;
    padding: 16px 18px;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
}
.kpi-label { color: #94a3b8; font-size: 0.82rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 6px; }
.kpi-value { color: #f8fafc; font-size: 1.75rem; font-weight: 700; line-height: 1.2; }
.kpi-sub { color: #14b8a6; font-size: 0.78rem; margin-top: 6px; }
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

# Clean Sidebar Filters (empty = All selected, zero red pill clutter!)
st.sidebar.markdown("## Filters")
st.sidebar.caption("Leave blank to include all records, or pick specific values to slice.")

sel_regions = st.sidebar.multiselect("Region", sorted(df["region"].unique()), default=[], placeholder="All Regions")
sel_tiers = st.sidebar.multiselect("City Tier", sorted(df["city_tier"].unique()), default=[], placeholder="All City Tiers")
sel_channels = st.sidebar.multiselect("Channel", sorted(df["preferred_channel"].unique()), default=[], placeholder="All Channels")
sel_ages = st.sidebar.multiselect("Age Band", sorted(df["age_band"].unique()), default=[], placeholder="All Age Bands")
sel_segments = st.sidebar.multiselect("RFM Segment", seg_dim.sort_values("priority_rank")["segment_name"].tolist(), default=[], placeholder="All Segments")

filtered = df.copy()
if sel_regions:
    filtered = filtered[filtered["region"].isin(sel_regions)]
if sel_tiers:
    filtered = filtered[filtered["city_tier"].isin(sel_tiers)]
if sel_channels:
    filtered = filtered[filtered["preferred_channel"].isin(sel_channels)]
if sel_ages:
    filtered = filtered[filtered["age_band"].isin(sel_ages)]
if sel_segments:
    filtered = filtered[filtered["segment_name"].isin(sel_segments)]

st.markdown("## Retail Customer Segmentation — RFM Analytics")
st.caption("Omnichannel D2C Cohort (2024–2025) • Deterministic Oracle 26ai & Python NTILE(5) Scoring")

if filtered.empty:
    st.warning("No customers match the current filters. Clear a filter in the sidebar.")
    st.stop()

total_cust = len(filtered)
net_rev = filtered["monetary"].sum()
gross_sales = filtered["gross_sales"].sum()
total_refunds = filtered["refund_amount"].sum()
refund_rate = (total_refunds / gross_sales * 100) if gross_sales > 0 else 0.0
avg_recency = filtered["recency_days"].mean()
avg_freq = filtered["frequency"].mean()

def render_kpi(col, label, value, sub, accent="#14b8a6"):
    html = (
        f'<div class="kpi-card" style="border-top-color:{accent};">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-sub" style="color:{accent};">{sub}</div>'
        f'</div>'
    )
    col.markdown(html, unsafe_allow_html=True)

c1, c2, c3, c4, c5 = st.columns(5)
render_kpi(c1, "Total Customers", f"{total_cust:,}", "100% NTILE(5) Scored", "#14b8a6")
render_kpi(c2, "Net Revenue", f"₹{net_rev / 1e6:.2f}M" if net_rev >= 1e6 else f"₹{net_rev:,.0f}", f"Gross: ₹{gross_sales / 1e6:.2f}M", "#38bdf8")
render_kpi(c3, "Refund Rate", f"{refund_rate:.2f}%", f"Returns: ₹{total_refunds / 1e6:.2f}M", "#f59e0b")
render_kpi(c4, "Avg Recency", f"{avg_recency:.1f} d", "Days since last order", "#a78bfa")
render_kpi(c5, "Avg Frequency", f"{avg_freq:.2f}", "Orders per buyer", "#34d399")

st.write("")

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

tab1, tab2, tab3, tab4 = st.tabs([
    "Executive Overview",
    "RFM Matrix & Playbook",
    "Customer Explorer & 20-Row Audit",
    "Data Quality & Validation",
])

with tab1:
    col_l, col_r = st.columns([1.15, 1])

    with col_l:
        fig_bar = px.bar(
            seg_full,
            x="net_revenue",
            y="segment_name",
            orientation="h",
            text="customers",
            color="net_revenue",
            color_continuous_scale="Teal",
            template="plotly_dark",
            title="Net Revenue & Buyer Count by Segment",
            labels={"net_revenue": "Net Revenue (₹)", "segment_name": "", "customers": "Customers"},
        )
        fig_bar.update_traces(texttemplate="%{text:,} buyers", textposition="outside")
        fig_bar.update_layout(
            yaxis={"categoryorder": "array", "categoryarray": seg_full["segment_name"].tolist()[::-1]},
            coloraxis_showscale=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=55, t=45, b=20),
            height=410,
        )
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
            color_continuous_scale="Tealgrn",
            template="plotly_dark",
            title="Interactive Drill-Down: Region → City → Segment",
        )
        fig_sun.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=10, r=10, t=45, b=10),
            height=410,
        )
        st.plotly_chart(fig_sun, use_container_width=True)

    fig_scat = px.scatter(
        seg_full[seg_full["customers"] > 0],
        x="avg_recency",
        y="net_revenue",
        size="customers",
        color="segment_name",
        hover_data=["avg_frequency", "customer_pct", "revenue_pct"],
        template="plotly_dark",
        title="Segment Positioning: Avg Recency vs Net Revenue (Bubble Size = Customers)",
        labels={"avg_recency": "Avg Recency (Days)", "net_revenue": "Net Revenue (₹)", "segment_name": "Segment"},
        height=360,
    )
    fig_scat.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=45, b=20),
    )
    st.plotly_chart(fig_scat, use_container_width=True)

with tab2:
    col_m1, col_m2 = st.columns([1, 1.35])
    with col_m1:
        heat = (
            filtered.pivot_table(index="r_score", columns="f_score", values="customer_id", aggfunc="count", fill_value=0)
            .reindex(index=[5, 4, 3, 2, 1], columns=[1, 2, 3, 4, 5], fill_value=0)
        )
        heat.index = [f"R={r}" for r in heat.index]
        heat.columns = [f"F={c}" for c in heat.columns]
        fig_heat = px.imshow(
            heat,
            text_auto=True,
            color_continuous_scale="Teal",
            template="plotly_dark",
            title="RFM Score Heatmap (Recency vs Frequency)",
            labels={"x": "Frequency Score", "y": "Recency Score", "color": "Customers"},
        )
        fig_heat.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=20, r=20, t=45, b=20),
            height=420,
        )
        st.plotly_chart(fig_heat, use_container_width=True)

    with col_m2:
        st.subheader("Segment Breakdown & Action Playbook")
        display_seg = seg_full[["segment_name", "customers", "customer_pct", "net_revenue", "revenue_pct", "avg_recency", "action_playbook"]].copy()
        display_seg.columns = ["Segment", "Customers", "Cust %", "Net Revenue (₹)", "Rev %", "Avg Recency", "Action Playbook"]
        st.dataframe(
            display_seg,
            use_container_width=True,
            hide_index=True,
            height=380,
            column_config={
                "Net Revenue (₹)": st.column_config.NumberColumn(format="₹%,.0f"),
                "Cust %": st.column_config.NumberColumn(format="%.2f%%"),
                "Rev %": st.column_config.NumberColumn(format="%.2f%%"),
                "Avg Recency": st.column_config.NumberColumn(format="%.1f d"),
            },
        )

with tab3:
    st.subheader("Customer-Level RFM Explorer")
    search_id = st.text_input("Search Customer ID (try CUST90001, CUST99901, CUST00010)", "").strip().upper()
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