"""Egypt Retail - Executive BI Dashboard (BIDM Section 5, Assignment 3)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Egypt Retail BI", page_icon="📊", layout="wide")

# Resolve the dataset path from this app.py file, not from the process working directory.
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "egypt_retail_sales.csv"
MARGIN_TARGET = 22.0  # % target used for KPI delta + alerts
CSAT_TARGET = 4.0


@st.cache_data
def load_data() -> pd.DataFrame:
    # Give a clear message in Streamlit if the CSV was not uploaded to GitHub
    # in the required data/ folder.
    if not DATA_PATH.is_file():
        st.error(
            "The dataset file was not found. Expected this file in your GitHub repository: "
            "data/egypt_retail_sales.csv"
        )
        st.code(
            f"Expected path: {DATA_PATH}\n"
            f"Files beside app.py: {[p.name for p in BASE_DIR.iterdir()]}"
        )
        st.stop()

    df = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    df["YearMonth"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    return df


def kpis(d: pd.DataFrame) -> dict:
    rev, prof = d["Revenue_EGP"].sum(), d["Profit_EGP"].sum()
    return {
        "Revenue": rev,
        "Profit": prof,
        "Margin": prof / rev * 100 if rev else 0.0,
        "Orders": d["Orders"].sum(),
        "Rating": d["Rating"].mean() if len(d) else 0.0,
        "ROAS": rev / d["Marketing_Spend_EGP"].sum() if d["Marketing_Spend_EGP"].sum() else 0.0,
    }


def pct_delta(now: float, before: float):
    return None if not before else f"{(now - before) / before * 100:+.1f}% vs prev. period"


df = load_data()

# ---------------------------------------------------------------- Sidebar filters
st.sidebar.header("🔎 Filters (OLAP Slice & Dice)")
min_d, max_d = df["Date"].min().date(), df["Date"].max().date()
date_range = st.sidebar.date_input("Date range", (min_d, max_d), min_value=min_d, max_value=max_d)
branches = st.sidebar.multiselect("Branch", sorted(df["Branch"].unique()), default=sorted(df["Branch"].unique()))
cats = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
chans = st.sidebar.multiselect("Channel", sorted(df["Channel"].unique()), default=sorted(df["Channel"].unique()))

st.title("📊 Egypt Retail – Executive BI Dashboard")
st.caption("Synthetic retail data, Jan 2025 – Jun 2026 • Slice, dice and drill with the sidebar filters")

# Guard: incomplete date range (user is mid-selection) or empty filters
if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Select both a start and an end date.")
    st.stop()
start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])

base = df[df["Branch"].isin(branches) & df["Category"].isin(cats) & df["Channel"].isin(chans)]
filtered = base[(base["Date"] >= start) & (base["Date"] <= end)]
if filtered.empty:
    st.warning("No data matches the current filters. Widen the date range or select more options.")
    st.stop()

# Previous period of equal length (same non-date filters) for deltas
span = end - start
prev = base[(base["Date"] >= start - span - pd.Timedelta(days=1)) & (base["Date"] < start)]
cur, old = kpis(filtered), kpis(prev)

# ---------------------------------------------------------------- KPI cards
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Revenue", f"EGP {cur['Revenue']/1e6:.2f}M", pct_delta(cur["Revenue"], old["Revenue"]))
c2.metric("Net Profit", f"EGP {cur['Profit']/1e6:.2f}M", pct_delta(cur["Profit"], old["Profit"]))
c3.metric("Profit Margin", f"{cur['Margin']:.1f}%", f"{cur['Margin'] - MARGIN_TARGET:+.1f} pts vs {MARGIN_TARGET:.0f}% target")
c4.metric("Orders", f"{cur['Orders']:,.0f}", pct_delta(cur["Orders"], old["Orders"]))
c5.metric("Avg Rating", f"{cur['Rating']:.2f} / 5", f"{cur['Rating'] - CSAT_TARGET:+.2f} vs {CSAT_TARGET:.1f} target")

# ---------------------------------------------------------------- Automated insight engine
st.subheader("💡 Automated Insights")
combo = (
    filtered.groupby(["Branch", "Category"], as_index=False)
    .agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"), Rating=("Rating", "mean"))
)
combo["Margin"] = combo["Profit"] / combo["Revenue"] * 100
worst = combo.sort_values("Margin").iloc[0]
top_branch = filtered.groupby("Branch")["Revenue_EGP"].sum().sort_values(ascending=False)

if worst["Margin"] < MARGIN_TARGET or worst["Rating"] < CSAT_TARGET:
    st.warning(
        f"⚠️ **Action needed:** {worst['Branch']} – {worst['Category']} has a {worst['Margin']:.1f}% margin "
        f"(target {MARGIN_TARGET:.0f}%) and a {worst['Rating']:.2f} rating. Investigate pricing, fulfilment and quality."
    )
else:
    st.success("✅ Every Branch × Category combination meets margin and satisfaction targets.")
st.info(
    f"🏆 **Top performer:** {top_branch.index[0]} leads with EGP {top_branch.iloc[0]/1e6:.2f}M "
    f"({top_branch.iloc[0]/top_branch.sum()*100:.1f}% of revenue)."
)

# ---------------------------------------------------------------- Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📈 Trend", "📊 Comparison", "🎯 ROI & Drill-down", "🏆 Scorecard & Data"])

with tab1:
    monthly = filtered.groupby("YearMonth", as_index=False).agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
    monthly["Margin_Pct"] = monthly["Profit"] / monthly["Revenue"] * 100
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Revenue"], name="Revenue (EGP)", marker_color="#3B82F6"), secondary_y=False)
    fig.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Margin_Pct"], name="Margin %", mode="lines+markers",
                             line=dict(color="#10B981", width=3)), secondary_y=True)
    fig.add_hline(y=MARGIN_TARGET, line_dash="dot", line_color="#F59E0B", secondary_y=True, annotation_text="Margin target")
    fig.update_layout(title="Monthly Revenue vs Profit Margin %", hovermode="x unified", template="plotly_dark")
    fig.update_yaxes(title_text="Revenue (EGP)", secondary_y=False)
    fig.update_yaxes(title_text="Margin %", secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    cat = filtered.groupby("Category", as_index=False).agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum")).sort_values("Revenue")
    cat["Margin"] = cat["Profit"] / cat["Revenue"] * 100
    fig = px.bar(cat, x="Revenue", y="Category", orientation="h", color="Margin", color_continuous_scale="Tealgrn",
                 text_auto=".3s", template="plotly_dark", title="Revenue by Category (colour = margin %)")
    st.plotly_chart(fig, use_container_width=True)

    mix = filtered.groupby("Channel", as_index=False)["Revenue_EGP"].sum()
    fig2 = px.pie(mix, names="Channel", values="Revenue_EGP", hole=0.5, template="plotly_dark", title="Channel Mix")
    st.plotly_chart(fig2, use_container_width=True)

with tab3:
    scat = filtered.groupby(["Branch", "Category", "YearMonth"], as_index=False).agg(
        Marketing=("Marketing_Spend_EGP", "sum"), Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
    scat["Profit"] = scat["Profit"].clip(lower=1)  # bubble size must be positive
    try:
        fig = px.scatter(scat, x="Marketing", y="Revenue", size="Profit", color="Category", hover_name="Branch",
                         trendline="ols", template="plotly_dark", title="Marketing Spend vs Revenue (bubble = profit)")
    except Exception:  # statsmodels missing or too few points for OLS
        fig = px.scatter(scat, x="Marketing", y="Revenue", size="Profit", color="Category", hover_name="Branch",
                         template="plotly_dark", title="Marketing Spend vs Revenue (bubble = profit)")
    st.plotly_chart(fig, use_container_width=True)

    sun = filtered.groupby(["Branch", "Category", "Channel"], as_index=False)["Revenue_EGP"].sum()
    fig2 = px.sunburst(sun, path=["Branch", "Category", "Channel"], values="Revenue_EGP",
                       template="plotly_dark", title="Drill-down: Branch → Category → Channel (click to zoom)")
    st.plotly_chart(fig2, use_container_width=True)

with tab4:
    sc = (
        filtered.groupby("Branch", as_index=False)
        .agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"), Avg_Rating=("Rating", "mean"))
    )
    sc["Margin"] = sc["Profit"] / sc["Revenue"] * 100
    sc["Revenue_M"] = sc["Revenue"] / 1e6
    trend = (filtered.groupby(["Branch", "YearMonth"])["Revenue_EGP"].sum().groupby("Branch").apply(lambda s: (s.tail(6) / 1e6).tolist()))
    sc["Monthly_Trend"] = sc["Branch"].map(trend)
    sc = sc.sort_values("Revenue", ascending=False)
    st.dataframe(
        sc[["Branch", "Revenue_M", "Margin", "Avg_Rating", "Monthly_Trend"]],
        use_container_width=True, hide_index=True,
        column_config={
            "Revenue_M": st.column_config.ProgressColumn("Revenue (EGP M)", format="%.1f", min_value=0, max_value=float(sc["Revenue_M"].max())),
            "Margin": st.column_config.NumberColumn("Margin %", format="%.1f%%"),
            "Avg_Rating": st.column_config.NumberColumn("CSAT", format="⭐ %.2f"),
            "Monthly_Trend": st.column_config.LineChartColumn("Last 6 months"),
        },
    )
    st.download_button("⬇️ Download filtered data (CSV)", filtered.drop(columns="YearMonth").to_csv(index=False).encode("utf-8"),
                       file_name="filtered_egypt_retail.csv", mime="text/csv")
    st.caption(f"{len(filtered):,} rows in current selection")
