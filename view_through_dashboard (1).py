
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="View-Through Dashboard", layout="wide")
st.title("📊 View-Through Dashboard")

@st.cache_data
def load_data(path):
    df = pd.read_csv(path, parse_dates=['Date'])
    # Ensure numeric types where possible
    for c in df.columns:
        if c not in ['Date','Month_Year','Month','Campaign']:
            df[c] = pd.to_numeric(df[c], errors='coerce')
    return df

df = load_data("cleaned_view_through_data.csv")
if df.empty:
    st.warning("No data found. Please check the input file.")
    st.stop()

# Header filters
col1, col2, col3 = st.columns([1,1,2])
with col1:
    months = sorted(df['Month_Year'].dropna().unique().tolist())
    sel_months = st.multiselect("Month", months, default=months[-3:] if len(months) >= 3 else months)
with col2:
    campaigns = sorted(df['Campaign'].dropna().unique().tolist())
    sel_campaigns = st.multiselect("Campaign", campaigns, default=campaigns[:5])
with col3:
    st.write(" ")
    st.write(" ")
    st.caption("Tip: Select multiple months/campaigns to compare trends and totals.")

# Apply filters
fdf = df.copy()
if sel_months:
    fdf = fdf[fdf['Month_Year'].isin(sel_months)]
if sel_campaigns:
    fdf = fdf[fdf['Campaign'].isin(sel_campaigns)]

# KPIs
kpi_cols = [c for c in ['Leads','Disb','Spent','CPL','CAC','CTR%','CPC','CPM'] if c in fdf.columns]
k1, k2, k3, k4 = st.columns(4)
def fmt(x):
    if pd.isna(x):
        return "-"
    if abs(x) >= 10000000:
        return f"{x/1e7:.2f} Cr"
    if abs(x) >= 100000:
        return f"{x/1e5:.2f} L"
    if abs(x) >= 1000:
        return f"{x/1e3:.2f} K"
    return f"{x:,.0f}"

with k1:
    leads = fdf['Leads'].sum() if 'Leads' in fdf else np.nan
    st.metric("Leads", fmt(leads))
with k2:
    disb = fdf['Disb'].sum() if 'Disb' in fdf else np.nan
    st.metric("Disbursals", fmt(disb))
with k3:
    spent = fdf['Spent'].sum() if 'Spent' in fdf else np.nan
    st.metric("Spend", fmt(spent))
with k4:
    cac = (fdf['CAC'].mean() if 'CAC' in fdf else (spent / disb if ('Spent' in fdf and 'Disb' in fdf and disb) else np.nan))
    st.metric("Avg CAC", f"{cac:,.2f}" if pd.notna(cac) else "-")

st.markdown("---")

# Trend chart (daily)
if not fdf.empty:
    trend_metric = st.selectbox("Trend metric", [c for c in ['Leads','Disb','Spent','CPL','CAC','CTR%','CPC','CPM'] if c in fdf.columns], index=0)
    fig_trend = px.line(fdf.sort_values('Date'), x='Date', y=trend_metric, color='Campaign', markers=True)
    fig_trend.update_layout(height=420, margin=dict(l=10,r=10,t=30,b=10))
    st.subheader("Daily Trend")
    st.plotly_chart(fig_trend, use_container_width=True)

# Comparison bar (by Campaign)
if not fdf.empty:
    comp_metric = st.selectbox("Comparison metric (by Campaign)", [c for c in ['Leads','Disb','Spent','CPL','CAC'] if c in fdf.columns], index=0)
    agg_func = 'sum' if comp_metric in ['Leads','Disb','Spent'] else 'mean'
    by_campaign = fdf.groupby('Campaign')[comp_metric].agg(agg_func).reset_index().sort_values(comp_metric, ascending=False)
    fig_bar = px.bar(by_campaign, x='Campaign', y=comp_metric)
    fig_bar.update_layout(height=420, margin=dict(l=10,r=10,t=30,b=10), xaxis_tickangle=-30)
    st.subheader("Campaign Comparison")
    st.plotly_chart(fig_bar, use_container_width=True)

st.markdown("---")
st.subheader("Raw Data")
st.dataframe(fdf, use_container_width=True, hide_index=True)

# Download
@st.cache_data
def to_csv_bytes(df):
    return df.to_csv(index=False).encode('utf-8')
st.download_button("Download Filtered CSV", data=to_csv_bytes(fdf), file_name="filtered_view_through.csv", mime="text/csv")
