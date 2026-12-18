# =============================================================================
# Online Shoppers Purchasing Intention | Interactive Conversion Dashboard
# Task 1 (student 20350477). Standalone Streamlit app.
#
# Run with:   streamlit run Task1.py
# Data:       online_shoppers_intention.csv in the same folder (raw UCI file).
#             If it is missing, the app downloads it from UCI (ucimlrepo) or
#             lets you upload it in the browser.
# =============================================================================
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import io
from pathlib import Path

st.set_page_config(page_title="Online Shoppers Conversion Dashboard", page_icon="🛒", layout="wide")

# ---------------------------------------------------------------------------
# Constants: one colour meaning across the whole app (same as the notebook)
# ---------------------------------------------------------------------------
NAVY, TEAL, AMBER, GREY, RED = "#1f3b57", "#2a9d8f", "#e9a23b", "#8d99ae", "#c44e52"
OUTCOME_COLORS = {"No purchase": GREY, "Purchase": TEAL}
MONTH_ORDER = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
VISITOR_ORDER = ["New", "Returning", "Other"]


# ---------------------------------------------------------------------------
# Data loading and cleaning (same steps as the Task 1 notebook, Part A)
# ---------------------------------------------------------------------------
RAW_FILE = Path(__file__).resolve().parent / "online_shoppers_intention.csv"
RENAME_MAP = {
    "Administrative": "admin_pages", "Administrative_Duration": "admin_duration",
    "Informational": "info_pages", "Informational_Duration": "info_duration",
    "ProductRelated": "product_pages", "ProductRelated_Duration": "product_duration",
    "BounceRates": "bounce_rate", "ExitRates": "exit_rate", "PageValues": "page_value",
    "SpecialDay": "special_day", "Month": "month", "OperatingSystems": "os_code",
    "Browser": "browser_code", "Region": "region_code", "TrafficType": "traffic_type_code",
    "VisitorType": "visitor_type", "Weekend": "weekend", "Revenue": "revenue",
}
CODE_COLS = {"os_code": ("os", "OS"), "browser_code": ("browser", "Browser"),
             "region_code": ("region", "Region"), "traffic_type_code": ("traffic_type", "Traffic")}
SKEWED = ["admin_pages", "admin_duration", "info_pages", "info_duration",
          "product_pages", "product_duration", "page_value"]


def group_rare(series, prefix, min_share=0.01):
    # Keep codes with >= 1% of sessions; merge the rest into 'Other'
    share = series.value_counts(normalize=True)
    keep = sorted(share[share >= min_share].index)
    return series.map(lambda v: f"{prefix} {v}" if v in keep else "Other")


def clean_data(raw):
    out = raw.rename(columns=RENAME_MAP).copy()
    for col in ["weekend", "revenue"]:                               # make sure these are Booleans
        if out[col].dtype != bool:
            out[col] = out[col].astype(str).str.upper().eq("TRUE")
    out = out.drop_duplicates(keep="first").reset_index(drop=True)   # remove exact duplicates
    for c in out.columns:                                             # missing-value safety net
        if out[c].isna().any():
            out[c] = out[c].fillna(out[c].median() if pd.api.types.is_numeric_dtype(out[c]) else "Unknown")
    out["month"] = out["month"].astype(str).replace({"June": "Jun"})
    out["month_num"] = out["month"].map({m: i + 1 for i, m in enumerate(MONTH_ORDER)}).astype(int)
    out["quarter"] = "Q" + ((out["month_num"] - 1) // 3 + 1).astype(str)
    out["visitor_type"] = out["visitor_type"].astype(str).replace(
        {"Returning_Visitor": "Returning", "New_Visitor": "New"})
    for old, (new, prefix) in CODE_COLS.items():                     # codes -> readable categories
        out[new] = group_rare(out[old], prefix)
        out = out.drop(columns=old)
    page_total = out[["admin_pages", "info_pages", "product_pages"]].sum(axis=1)
    out["timing_gap_flag"] = (                                        # anomaly flags (rows kept)
        ((out.admin_pages > 0) & (out.admin_duration == 0)) |
        ((out.info_pages > 0) & (out.info_duration == 0)) |
        ((out.product_pages > 0) & (out.product_duration == 0))).astype(int)
    out["no_pageview_flag"] = (page_total == 0).astype(int)
    out["bounce_gt_exit_flag"] = (out.bounce_rate > out.exit_rate).astype(int)
    for c in SKEWED:                                                  # 99th-percentile cap + log
        out[c + "_capped"] = out[c].clip(upper=out[c].quantile(0.99))
        out[c + "_log"] = np.log1p(out[c + "_capped"].clip(lower=0))
    out["total_pages"] = page_total
    out["total_duration"] = out[["admin_duration", "info_duration", "product_duration"]].sum(axis=1)
    out["avg_time_per_page"] = np.where(page_total > 0, out["total_duration"] / page_total.clip(lower=1), 0.0)
    out["product_focus"] = np.where(page_total > 0, out["product_pages"] / page_total.clip(lower=1), 0.0)
    out["has_page_value"] = (out["page_value"] > 0).astype(int)
    out["special_day_flag"] = (out["special_day"] > 0).astype(int)
    return out


@st.cache_data
def load_data(raw_bytes=None):
    if raw_bytes is not None:                                         # file uploaded in the browser
        raw = pd.read_csv(io.BytesIO(raw_bytes))
    elif RAW_FILE.exists():                                           # CSV next to this script
        raw = pd.read_csv(RAW_FILE)
    else:                                                             # download from UCI
        from ucimlrepo import fetch_ucirepo
        ds = fetch_ucirepo(id=468)
        raw = pd.concat([ds.data.features, ds.data.targets], axis=1)
    data = clean_data(raw)
    present = [m for m in MONTH_ORDER if m in set(data["month"])]
    data["month"] = pd.Categorical(data["month"], categories=present, ordered=True)
    data["visitor_type"] = pd.Categorical(data["visitor_type"], categories=VISITOR_ORDER)
    data["outcome"] = np.where(data["revenue"], "Purchase", "No purchase")
    data["day_type"] = np.where(data["weekend"], "Weekend", "Weekday")
    return data


def conv_table(data, by):
    g = data.groupby(by, observed=True)["revenue"].agg(sessions="size", purchases="sum").reset_index()
    g["conversion_pct"] = g["purchases"] / g["sessions"] * 100
    return g


def wilson_ci(k, n, z=1.96):
    p = k / n
    denom = 1 + z ** 2 / n
    centre = (p + z ** 2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / denom
    return (centre - half) * 100, (centre + half) * 100


try:
    df = load_data()
except Exception:
    st.warning("online_shoppers_intention.csv was not found next to this script and could not be "
               "downloaded from UCI. Upload the file to continue.")
    upload = st.file_uploader("Upload online_shoppers_intention.csv", type="csv")
    if upload is None:
        st.stop()
    df = load_data(upload.getvalue())
BASE_CONV = df["revenue"].mean() * 100

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")
st.sidebar.caption("Every chart and KPI updates with these filters.")
months = st.sidebar.multiselect("Month", list(df["month"].cat.categories), default=list(df["month"].cat.categories))
visitors = st.sidebar.multiselect("Visitor type", [v for v in VISITOR_ORDER if v in set(df["visitor_type"].astype(str))],
                                  default=[v for v in VISITOR_ORDER if v in set(df["visitor_type"].astype(str))])
day_types = st.sidebar.multiselect("Day type", ["Weekday", "Weekend"], default=["Weekday", "Weekend"])
traffic_all = sorted(df["traffic_type"].unique(), key=lambda s: (s == "Other", len(s), s))
traffic = st.sidebar.multiselect("Traffic source", traffic_all, default=traffic_all)
region_all = sorted(df["region"].unique(), key=lambda s: (len(s), s))
regions = st.sidebar.multiselect("Region", region_all, default=region_all)
pv_only = st.sidebar.toggle("Only sessions that reached a valued page (page value > 0)", value=False)
drop_flags = st.sidebar.toggle("Exclude flagged anomaly sessions", value=False,
                               help="Timing gaps, zero-page sessions and bounce > exit (see notebook Section 4.6).")

mask = (df["month"].isin(months) & df["visitor_type"].isin(visitors) & df["day_type"].isin(day_types)
        & df["traffic_type"].isin(traffic) & df["region"].isin(regions))
if pv_only:
    mask &= df["page_value"] > 0
if drop_flags:
    mask &= df[["timing_gap_flag", "no_pageview_flag", "bounce_gt_exit_flag"]].sum(axis=1) == 0
fdf = df[mask].copy()

st.sidebar.markdown("---")
st.sidebar.metric("Sessions selected", f"{len(fdf):,}", f"{len(fdf) / len(df):.0%} of all")

# ---------------------------------------------------------------------------
# Header and KPI row
# ---------------------------------------------------------------------------
st.title("🛒 Online Shoppers Conversion Dashboard")
st.caption("Online Shoppers Purchasing Intention Dataset (Sakar & Kastro, 2018, UCI). "
           "Clean data from the Task 1 notebook. Teal = purchase, grey = no purchase, red dashed = average.")

if fdf.empty:
    st.warning("No sessions match the current filters. Widen the selection in the sidebar.")
    st.stop()

conv_now = fdf["revenue"].mean() * 100
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Sessions", f"{len(fdf):,}")
k2.metric("Purchases", f"{int(fdf['revenue'].sum()):,}")
k3.metric("Conversion rate", f"{conv_now:.1f}%", f"{conv_now - BASE_CONV:+.1f} pts vs all")
k4.metric("Median product pages", f"{fdf['product_pages'].median():.0f}",
          f"{fdf['product_pages'].median() - df['product_pages'].median():+.0f} vs all")
k5.metric("Median exit rate", f"{fdf['exit_rate'].median():.2%}",
          f"{(fdf['exit_rate'].median() - df['exit_rate'].median()) * 100:+.2f} pts vs all", delta_color="inverse")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["1 · Overview", "2 · On-site behaviour", "3 · Timing & segments",
                                              "4 · Conversion drivers", "Data", "About"])


def style(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10), legend_title_text="",
                      font=dict(size=12), title_font=dict(size=15))
    return fig


# ---------------------------------------------------------------------------
# Tab 1: Overview (Q1, Q2, Q3)
# ---------------------------------------------------------------------------
with tab1:
    st.caption("How often visitors buy, when they come and who they are.")
    c1, c2 = st.columns([1, 2])
    counts = fdf["outcome"].value_counts().reindex(["No purchase", "Purchase"]).fillna(0)
    fig = go.Figure(go.Pie(labels=counts.index, values=counts.values, hole=0.55, sort=False,
                           marker_colors=[GREY, TEAL], textinfo="percent+label"))
    fig.add_annotation(text=f"<b>{conv_now:.1f}%</b><br>conversion", showarrow=False, font_size=16)
    c1.plotly_chart(style(fig.update_layout(title="Q1 Purchase share", showlegend=False)), width="stretch")

    m = conv_table(fdf, "month")
    fig = go.Figure()
    fig.add_bar(x=m["month"].astype(str), y=m["sessions"], name="Sessions", marker_color="#d9dee6", yaxis="y")
    fig.add_scatter(x=m["month"].astype(str), y=m["conversion_pct"], name="Conversion %", yaxis="y2",
                    mode="lines+markers+text", text=m["conversion_pct"].round(0).astype(int).astype(str) + "%",
                    textposition="top center", line=dict(color=TEAL, width=3))
    fig.update_layout(title="Q2 Sessions and conversion by month", yaxis=dict(title="Sessions"),
                      yaxis2=dict(title="Conversion %", overlaying="y", side="right", showgrid=False,
                                  range=[0, max(m["conversion_pct"].max() * 1.3, 1)]))
    fig.add_hline(y=BASE_CONV, line_dash="dash", line_color=RED, yref="y2")
    c2.plotly_chart(style(fig), width="stretch")

    v = fdf.groupby(["visitor_type", "outcome"], observed=True).size().reset_index(name="sessions")
    fig = px.bar(v, x="visitor_type", y="sessions", color="outcome", color_discrete_map=OUTCOME_COLORS,
                 title="Q3 Sessions by visitor type and outcome", category_orders={"outcome": ["No purchase", "Purchase"]})
    st.plotly_chart(style(fig), width="stretch")
    best = m.loc[m["conversion_pct"].idxmax()]
    st.info(f"**Insight:** in the current selection the best month is **{best['month']}** "
            f"({best['conversion_pct']:.1f}% conversion on {int(best['sessions']):,} sessions).")

# ---------------------------------------------------------------------------
# Tab 2: On-site behaviour (Q5, Q6, Q7, Q8)
# ---------------------------------------------------------------------------
with tab2:
    st.caption("How buyers behave differently from non-buyers during the session.")
    c1, c2 = st.columns(2)
    fig = px.violin(fdf, x="visitor_type", y="product_pages_capped", color="outcome", box=True,
                    color_discrete_map=OUTCOME_COLORS, title="Q5 Product pages viewed (capped at 99th pct)",
                    category_orders={"outcome": ["No purchase", "Purchase"]})
    c1.plotly_chart(style(fig), width="stretch")
    long = fdf.melt(id_vars="outcome", value_vars=["bounce_rate", "exit_rate"], var_name="metric", value_name="rate")
    fig = px.box(long, x="metric", y="rate", color="outcome", color_discrete_map=OUTCOME_COLORS, points=False,
                 title="Q6 Bounce and exit rates by outcome", category_orders={"outcome": ["No purchase", "Purchase"]})
    c2.plotly_chart(style(fig.update_yaxes(tickformat=".0%")), width="stretch")
    c3, c4 = st.columns(2)
    fig = px.histogram(fdf.assign(minutes=fdf["product_duration_capped"] / 60), x="minutes", color="outcome",
                       histnorm="probability density", nbins=60, barmode="overlay", opacity=0.6,
                       color_discrete_map=OUTCOME_COLORS, title="Q7 Minutes on product pages (density)")
    c3.plotly_chart(style(fig), width="stretch")
    sample = fdf.sample(min(len(fdf), 4000), random_state=42)
    fig = px.scatter(sample, x="bounce_rate", y="exit_rate", color="outcome", opacity=0.5,
                     color_discrete_map=OUTCOME_COLORS, title="Q8 Bounce vs exit rate (sample of up to 4,000)")
    fig.add_shape(type="line", x0=0, y0=0, x1=0.2, y1=0.2, line=dict(dash="dash", color=NAVY))
    c4.plotly_chart(style(fig), width="stretch")
    med = fdf.groupby("outcome")["product_duration"].median() / 60
    if {"Purchase", "No purchase"} <= set(med.index):
        st.info(f"**Insight:** buyers spend a median of **{med['Purchase']:.1f} min** on product pages, "
                f"against **{med['No purchase']:.1f} min** for non-buyers.")

# ---------------------------------------------------------------------------
# Tab 3: Timing and segments (Q4, Q10, Q11, Q15)
# ---------------------------------------------------------------------------
with tab3:
    st.caption("When buyers come and which audiences convert. Small groups are less certain.")
    g = fdf.groupby(["visitor_type", "month"], observed=True)["revenue"].agg(["mean", "size"]).reset_index()
    g["conversion_pct"] = np.where(g["size"] >= 30, g["mean"] * 100, np.nan)
    heat = g.pivot(index="visitor_type", columns="month", values="conversion_pct")
    fig = px.imshow(heat, text_auto=".0f", color_continuous_scale="YlGnBu", aspect="auto",
                    title="Q4 Conversion % by visitor type and month (blank: fewer than 30 sessions)")
    st.plotly_chart(style(fig, 300), width="stretch")
    c1, c2 = st.columns(2)
    t = conv_table(fdf, "traffic_type").sort_values("conversion_pct")
    fig = px.scatter(t, x="conversion_pct", y="traffic_type", size="sessions", color="conversion_pct",
                     color_continuous_scale=[[0, GREY], [1, TEAL]], title="Q10 Conversion % by traffic source (size = sessions)")
    fig.add_vline(x=BASE_CONV, line_dash="dash", line_color=RED)
    c1.plotly_chart(style(fig, 420), width="stretch")
    s = conv_table(fdf, "special_day")
    s["low"], s["high"] = wilson_ci(s["purchases"], s["sessions"])
    fig = go.Figure(go.Scatter(x=s["special_day"].astype(str), y=s["conversion_pct"], mode="lines+markers",
                               line=dict(color=NAVY), error_y=dict(type="data", symmetric=False,
                               array=s["high"] - s["conversion_pct"], arrayminus=s["conversion_pct"] - s["low"])))
    fig.add_hline(y=BASE_CONV, line_dash="dash", line_color=RED)
    fig.update_layout(title="Q11 Conversion % by closeness to a special day (95% CI)", xaxis_title="special_day")
    c2.plotly_chart(style(fig, 420), width="stretch")
    r = conv_table(fdf, "region")
    r["low"], r["high"] = wilson_ci(r["purchases"], r["sessions"])
    r = r.sort_values("region", key=lambda s: s.str.len() * 100 + s.str[-1:].map(ord))
    fig = go.Figure(go.Scatter(x=r["region"], y=r["conversion_pct"], mode="markers", marker=dict(size=10, color=NAVY),
                               error_y=dict(type="data", symmetric=False, array=r["high"] - r["conversion_pct"],
                                            arrayminus=r["conversion_pct"] - r["low"])))
    fig.add_hline(y=BASE_CONV, line_dash="dash", line_color=RED)
    fig.update_layout(title="Q15 Conversion % by region with Wilson 95% intervals")
    st.plotly_chart(style(fig), width="stretch")

# ---------------------------------------------------------------------------
# Tab 4: Conversion drivers (Q9, Q12, Q13, Q14)
# ---------------------------------------------------------------------------
with tab4:
    st.caption("What drives purchase and where visitors drop out.")
    c1, c2 = st.columns(2)
    bands = pd.cut(fdf["page_value"], [-0.001, 0, 10, 25, 50, 100, np.inf],
                   labels=["0", "0-10", "10-25", "25-50", "50-100", ">100"])
    b = conv_table(fdf.assign(pv_band=bands), "pv_band")
    fig = px.bar(b, x="pv_band", y="conversion_pct", text=b["conversion_pct"].round(0).astype(int).astype(str) + "%",
                 hover_data=["sessions"], color_discrete_sequence=[TEAL], title="Q12 Conversion % by page value band")
    fig.add_hline(y=BASE_CONV, line_dash="dash", line_color=RED)
    c1.plotly_chart(style(fig), width="stretch")
    keep = pd.Series(True, index=fdf.index)
    stages = []
    for name, cond in [("All sessions", keep), ("Browsed products", fdf["product_pages"] >= 1),
                       ("Engaged (>=10 product pages)", fdf["product_pages"] >= 10),
                       ("Reached valued page", fdf["page_value"] > 0), ("Purchased", fdf["revenue"])]:
        keep = keep & cond
        stages.append((name, int(keep.sum())))
    fig = go.Figure(go.Funnel(y=[s[0] for s in stages], x=[s[1] for s in stages], textinfo="value+percent initial",
                              marker=dict(color=[NAVY, "#2f5d7c", "#3b7f8f", TEAL, AMBER])))
    c2.plotly_chart(style(fig.update_layout(title="Q13 Purchase-path funnel")), width="stretch")
    cols = ["admin_pages", "info_pages", "product_pages", "product_duration", "avg_time_per_page", "product_focus",
            "bounce_rate", "exit_rate", "page_value", "special_day"]
    corr = fdf[cols].assign(revenue=fdf["revenue"].astype(int)).corr(method="spearman")
    fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                    title="Q9 Spearman correlation (hover for values)")
    st.plotly_chart(style(fig, 520), width="stretch")
    rho = corr["revenue"].drop("revenue").sort_values(ascending=False)
    st.info(f"**Insight:** the feature most strongly related to purchase in this selection is "
            f"**{rho.index[0]}** (Spearman rho = {rho.iloc[0]:.2f}).")

# ---------------------------------------------------------------------------
# Tab 5: Data and download
# ---------------------------------------------------------------------------
with tab5:
    st.subheader("Filtered data")
    show_cols = ["month", "visitor_type", "day_type", "traffic_type", "region", "product_pages", "product_duration",
                 "bounce_rate", "exit_rate", "page_value", "special_day", "outcome"]
    st.dataframe(fdf[show_cols].head(1000), width="stretch", height=380)
    st.caption(f"Showing the first {min(1000, len(fdf)):,} of {len(fdf):,} selected sessions.")
    st.subheader("Summary statistics")
    st.dataframe(fdf[["product_pages", "product_duration", "bounce_rate", "exit_rate", "page_value"]].describe().T.round(3),
                 width="stretch")
    st.download_button("Download filtered data (CSV)", fdf.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_online_shoppers.csv", mime="text/csv")

# ---------------------------------------------------------------------------
# Tab 6: About
# ---------------------------------------------------------------------------
with tab6:
    st.markdown(
        "**Data source.** Sakar, C. & Kastro, Y. (2018). *Online Shoppers Purchasing Intention Dataset* [Dataset]. "
        "UCI Machine Learning Repository. https://doi.org/10.24432/C5F88Q\n\n"
        "**Cleaning.** 125 exact duplicates removed; codes converted to categories (levels under 1% grouped as "
        "'Other'); 'June' standardised to 'Jun'; skewed features capped at the 99th percentile in separate columns; "
        "logical anomalies flagged, not deleted. Full details are in the Task 1 notebook.\n\n"
        "**Reading the charts.** Teal = purchase, grey = no purchase, red dashed line = overall conversion of the "
        "full clean dataset. Error bars are 95% Wilson confidence intervals.")