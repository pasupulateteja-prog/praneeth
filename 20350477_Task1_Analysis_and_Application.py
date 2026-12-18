#!/usr/bin/env python
# coding: utf-8

# PART B onwards only: preprocessing section intentionally excluded.
# This script retains the original code from the EDA section through the closing section.

# # PART B: EXPLORATORY DATA ANALYSIS
# 
# ## 9. Chart toolkit
# 
# **Purpose.** All fifteen charts share one colour scheme and a few helper functions, so the charts look like one family and the dashboards in Part C look consistent.
# 
# **What the code does.**
# 
# 1. Defines a small palette with a fixed meaning for each colour: **teal = purchase**, **grey = no purchase**, navy for neutral volumes, amber for highlights and red for the overall-average reference line. Using colour consistently means a reader learns the code once and can read every chart.
# 2. `conv_table(data, by)` groups the data by any column and returns sessions, purchases and conversion % for each group. Almost every chart needs this, so it is written once.
# 3. `show(fig)` tidies the layout and displays a figure.
# 
# **Design principle.** Every chart in Part B is written as a function that draws onto a matplotlib axis (`ax`) supplied by the caller. The same function is therefore used twice: once on its own in Part B (with interpretation) and once inside a dashboard in Part C. This avoids copy-and-paste code and guarantees the dashboards show exactly the charts that were analysed.

# In[24]:


# ---------------------------------------------------------------------------
# Palette: each colour has ONE meaning across all charts and dashboards
# ---------------------------------------------------------------------------
NAVY, TEAL, AMBER, GREY, RED, LIGHT = "#1f3b57", "#2a9d8f", "#e9a23b", "#8d99ae", "#c44e52", "#d9dee6"
OUTCOME_COLORS = {"No purchase": GREY, "Purchase": TEAL}
OVERALL = df["revenue"].mean() * 100          # overall conversion % of the clean data (reference line)

def conv_table(data, by):
    # Sessions, purchases and conversion % for each level of `by`
    g = data.groupby(by, observed=True)["revenue"].agg(sessions="size", purchases="sum")
    g["conversion_pct"] = g["purchases"] / g["sessions"] * 100
    return g

def show(fig):
    # Consistent finishing for stand-alone charts
    fig.tight_layout()
    plt.show()

print(f"Overall conversion rate in the clean data: {OVERALL:.2f}%")


# ## 10. Fifteen questions, fifteen charts
# 
# Each sub-section follows the same structure: **the question**, **why this chart type was chosen**, **what the code does**, the chart itself with a supporting table, and an **interpretation** that answers the question in business terms.
# 
# ---
# 
# ### Q1. What share of sessions end in a purchase? (Donut chart)
# 
# **Why a donut chart?** The question is about a *part-to-whole* split with only two categories. A donut shows the split instantly and leaves space in the centre for the headline number. With more than three or four categories a bar chart would be better, but for two categories the donut is clear and familiar to business readers.
# 
# **What the code does.** Counts sessions by outcome, draws a ring with the purchase share in teal, labels each slice with its count and percentage, and writes the overall conversion rate in the centre.

# In[25]:


def g01_conversion_donut(ax, data):
    # Q1: part-to-whole split of purchase vs no purchase
    counts = data["outcome"].value_counts().reindex(["No purchase", "Purchase"]).fillna(0)
    _, _, pct_txt = ax.pie(counts, labels=[f"{k}\n{int(v):,} sessions" for k, v in counts.items()],
                           colors=[GREY, TEAL], autopct="%1.1f%%", startangle=90, counterclock=False,
                           pctdistance=0.79, wedgeprops=dict(width=0.42, edgecolor="white"),
                           textprops=dict(fontsize=9))
    for t in pct_txt:
        t.set_color("white"); t.set_fontweight("bold")
    rate = counts["Purchase"] / counts.sum()
    ax.text(0, 0, f"{rate:.1%}\nconversion", ha="center", va="center", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_title("Q1  Share of sessions ending in a purchase")
    ax.axis("equal")
    return counts.to_frame("sessions").assign(share_pct=lambda t: t.sessions / t.sessions.sum() * 100)

fig, ax = plt.subplots(figsize=(6.5, 5.5))
q1_tbl = g01_conversion_donut(ax, df)
show(fig)
display(q1_tbl.round(2))


# **Interpretation (Q1).** Only **about 15.6% of sessions (1,908 of 12,205) end in a purchase**; roughly 84 out of every 100 visits leave without buying. This is the baseline against which every later conversion rate is judged: a segment is only "good" if it converts clearly above 15.6%. It also confirms the target is imbalanced, which matters for any predictive model.

# ### Q2. How do traffic volume and conversion move across the months? (Combined bar and line chart, dual axis)
# 
# **Why a combined chart?** Two different measures are needed at once: the *volume* of sessions (a count, best shown as bars) and the *conversion rate* (a percentage, best shown as a line that emphasises the trend). Putting them on one chart with two y-axes shows whether busy months are also good months. The red dashed line marks the overall conversion rate for reference.
# 
# **What the code does.** Uses `conv_table()` by month, draws light bars for sessions on the left axis, a teal line with labelled points for conversion on a second (right) axis created with `twinx()`, and adds the overall-average reference line and a combined legend.

# In[26]:


from matplotlib.lines import Line2D
from matplotlib.patches import Patch

def g02_month_combo(ax, data):
    # Q2: volume (bars, left axis) and conversion % (line, right axis) by month
    t = conv_table(data, "month")
    overall = data["revenue"].mean() * 100
    x = t.index.astype(str)
    ax.bar(x, t["sessions"], color=LIGHT, edgecolor=GREY)
    ax.set_ylabel("Sessions")
    ax2 = ax.twinx()
    ax2.plot(x, t["conversion_pct"], color=TEAL, marker="o", lw=2.2)
    ax2.axhline(overall, color=RED, ls="--", lw=1)
    for xi, yi in zip(x, t["conversion_pct"]):
        ax2.annotate(f"{yi:.0f}%", (xi, yi), textcoords="offset points", xytext=(0, 7),
                     ha="center", fontsize=8, color=TEAL, fontweight="bold")
    ax2.set_ylim(0, t["conversion_pct"].max() * 1.3)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.set_ylabel("Conversion %"); ax2.grid(False)
    ax.legend(handles=[Patch(color=LIGHT, label="Sessions"),
                       Line2D([], [], color=TEAL, marker="o", label="Conversion %"),
                       Line2D([], [], color=RED, ls="--", label=f"Overall {overall:.1f}%")],
              loc="upper left", fontsize=8)
    ax.set_title("Q2  Sessions (bars) and conversion % (line) by month")
    return t

fig, ax = plt.subplots(figsize=(10, 5))
q2_tbl = g02_month_combo(ax, df)
show(fig)
display(q2_tbl.round(2).T)


# **Interpretation (Q2).** Volume and conversion do **not** move together.
# 
# * **May is the busiest month (3,329 sessions) but converts below average (about 11%).** March behaves the same way.
# * **November combines high volume (2,982 sessions) with the best conversion (about 25%)**, so it is the single most valuable month, almost certainly linked to pre-Christmas and Black Friday shopping.
# * The second half of the year (Jul to Nov) converts above average, while February converts at under 2%.
# * December has high traffic but its conversion falls back to about 13%, suggesting much December browsing is late research or price checking rather than buying.
# 
# **Business implication:** marketing spend in May attracts many visitors who do not buy; the autumn months, especially October and November, deserve the strongest conversion-focused campaigns.

# ### Q3. How are sessions split between visitor types and outcomes? (Stacked bar chart)
# 
# **Why a stacked bar?** The question has two layers: how big each visitor group is (*total bar height*) and how many in each group buy (*teal segment*). A stacked bar shows both at once. A label above each bar gives the group's conversion rate and size so that a small group with a high rate is not overlooked.
# 
# **What the code does.** Builds a cross-tabulation of visitor type by outcome, draws the "No purchase" segment in grey and stacks the "Purchase" segment in teal on top, then writes the conversion % and session count above each bar.

# In[27]:


def g03_visitor_stack(ax, data):
    # Q3: group size (bar height) and buyers (teal segment) per visitor type
    ct = pd.crosstab(data["visitor_type"], data["outcome"]).reindex(columns=["No purchase", "Purchase"], fill_value=0)
    ct = ct[ct.sum(axis=1) > 0]
    x = ct.index.astype(str)
    ax.bar(x, ct["No purchase"], color=GREY, label="No purchase")
    ax.bar(x, ct["Purchase"], bottom=ct["No purchase"], color=TEAL, label="Purchase")
    totals = ct.sum(axis=1)
    for xi, tot, buy in zip(x, totals, ct["Purchase"]):
        ax.text(xi, tot * 1.02, f"{buy / tot:.1%} buy\n(n={tot:,})", ha="center", va="bottom", fontsize=8.5)
    ax.set_ylim(0, totals.max() * 1.22)
    ax.set_ylabel("Sessions"); ax.legend(fontsize=8)
    ax.set_title("Q3  Sessions by visitor type, split by outcome")
    return ct.assign(total=totals, conversion_pct=ct["Purchase"] / totals * 100)

fig, ax = plt.subplots(figsize=(7.5, 5))
q3_tbl = g03_visitor_stack(ax, df)
show(fig)
display(q3_tbl.round(2))


# **Interpretation (Q3).** **Returning visitors dominate the traffic (10,431 sessions, about 85%) but convert at only about 14%**, below the overall rate. **New visitors are a much smaller group (1,693 sessions) yet convert at about 25%**, close to double the returning rate. The "Other" group is too small (81 sessions) to draw firm conclusions.
# 
# This is counter-intuitive, because returning customers are usually assumed to be the most loyal buyers. A plausible explanation is that many returning sessions are browsing, comparing or checking orders, whereas new visitors often arrive with a specific purchase in mind (for example from a search advert). **Business implication:** first-visit experience and acquisition campaigns pay off; returning visitors need re-engagement prompts (saved baskets, reminders, personalised offers) to convert their frequent visits into purchases.

# ### Q4. Does the visitor-type effect hold in every month? (Annotated heatmap)
# 
# **Why a heatmap?** The question crosses two categorical variables (visitor type × month) and asks about a rate in each combination. A heatmap shows the whole grid at once, uses colour intensity for the rate and prints the exact value in each cell. Cells based on fewer than 30 sessions are left blank, because a rate computed from a handful of sessions is unreliable and could mislead.
# 
# **What the code does.** Groups by visitor type and month, computes the conversion % and the number of sessions per cell, hides cells with fewer than 30 sessions, and draws the annotated heatmap with a colour bar.

# In[28]:


def g04_month_visitor_heatmap(ax, data, min_n=30):
    # Q4: conversion % for every visitor type x month cell; small cells hidden
    g = data.groupby(["visitor_type", "month"], observed=True)["revenue"].agg(["mean", "size"])
    conv = (g["mean"].unstack() * 100)
    n = g["size"].unstack()
    conv = conv.where(n >= min_n)
    sns.heatmap(conv, annot=True, fmt=".0f", cmap="YlGnBu", linewidths=0.5, vmin=0,
                cbar_kws={"label": "Conversion %"}, ax=ax, annot_kws={"fontsize": 8})
    ax.set_xlabel(""); ax.set_ylabel("")
    ax.set_title(f"Q4  Conversion % by visitor type and month (blank: n < {min_n})")
    return conv

fig, ax = plt.subplots(figsize=(10, 3.8))
q4_tbl = g04_month_visitor_heatmap(ax, df)
show(fig)
display(q4_tbl.round(1))


# **Interpretation (Q4).** The pattern is **consistent**: in almost every month the "New" row is darker (higher conversion) than the "Returning" row, so the visitor-type effect seen in Q3 is not caused by one unusual month. The seasonal pattern from Q2 also holds within each visitor group: both groups convert best in the autumn, peaking in November. Most "Other" cells are blank because the group is too small, which itself is a useful finding: that segment cannot be analysed reliably.

# ### Q5. Do buyers browse more product pages, for every visitor type? (Split violin plot)
# 
# **Why a split violin?** A box plot only shows five summary numbers, whereas a violin shows the **full shape** of a distribution. Splitting each violin in half (grey = no purchase, teal = purchase) puts the two outcomes side by side for direct comparison, and repeating this for each visitor type shows whether the pattern holds across segments. The log-transformed page count from Section 4.7 is used so the long tail does not flatten the shapes; the axis is relabelled in real page counts for readability.
# 
# **What the code does.** Draws `sns.violinplot` with `split=True`, the quartiles drawn inside each half, and y-axis ticks converted back from log scale to page counts.

# In[29]:


PAGE_TICKS = [0, 1, 5, 10, 25, 50, 100, 250]

def g05_product_pages_violin(ax, data):
    # Q5: full distribution of product pages viewed, by outcome and visitor type
    sub = data[data["visitor_type"].isin(data["visitor_type"].value_counts()[lambda s: s > 0].index)]
    sns.violinplot(data=sub, x="visitor_type", y="product_pages_log", hue="outcome", split=True,
                   inner="quart", cut=0, palette=OUTCOME_COLORS, ax=ax, density_norm="width")
    ax.set_yticks(np.log1p(PAGE_TICKS)); ax.set_yticklabels(PAGE_TICKS)
    ax.set_ylabel("Product pages viewed (log scale)"); ax.set_xlabel("")
    ax.legend(title="", fontsize=8, loc="lower right")
    ax.set_title("Q5  Product pages viewed by outcome and visitor type")
    return sub.groupby(["visitor_type", "outcome"], observed=True)["product_pages"].median().unstack()

fig, ax = plt.subplots(figsize=(9, 5))
q5_tbl = g05_product_pages_violin(ax, df)
show(fig)
display(q5_tbl.rename_axis(columns="median product pages"))


# **Interpretation (Q5).** In every visitor group the teal half (buyers) sits **higher** than the grey half: buying sessions view clearly more product pages. Overall, the median buyer views about 29 product pages against about 16 for non-buyers. The grey halves also have a thick lower tail of sessions with very few product pages, which are visits that ended before any real browsing began. **Business implication:** getting visitors deeper into the product catalogue (related products, "you may also like", good search and filters) is associated with buying.

# ### Q6. Are bounce and exit rates lower in buying sessions? (Grouped box plot)
# 
# **Why a grouped box plot?** Bounce and exit rates are on the same 0 to 0.2 scale, so they can share one axis. Box plots compare medians and spreads compactly, and grouping by outcome puts buyers and non-buyers next to each other for both metrics. Extreme points are hidden (`showfliers=False`) so the boxes are readable; the medians are printed in the table.
# 
# **What the code does.** Reshapes the two rate columns into "long" format with `melt` (one row per session and metric), then draws a box for each metric and outcome combination.

# In[30]:


def g06_rates_box(ax, data):
    # Q6: bounce and exit rate distributions for buyers vs non-buyers
    long = data.melt(id_vars="outcome", value_vars=["bounce_rate", "exit_rate"],
                     var_name="metric", value_name="rate")
    long["metric"] = long["metric"].map({"bounce_rate": "Bounce rate", "exit_rate": "Exit rate"})
    sns.boxplot(data=long, x="metric", y="rate", hue="outcome", palette=OUTCOME_COLORS,
                showfliers=False, width=0.6, ax=ax)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(xmax=1, decimals=0))
    ax.set_xlabel(""); ax.set_ylabel("Rate"); ax.legend(title="", fontsize=8)
    ax.set_title("Q6  Bounce and exit rates by outcome")
    return long.groupby(["metric", "outcome"], observed=True)["rate"].median().unstack()

fig, ax = plt.subplots(figsize=(8, 5))
q6_tbl = g06_rates_box(ax, df)
show(fig)
display((q6_tbl * 100).round(2).rename_axis(columns="median rate (%)"))


# **Interpretation (Q6).** Both rates are **much lower for buyers**. The median exit rate is about 1.6% for buying sessions against about 2.8% for non-buying sessions, and the boxes for non-buyers stretch much higher. Buyers' bounce rates sit very close to zero. This makes intuitive sense: a buyer moves through several pages to reach the checkout, so each page is less often the last one. **Business implication:** pages with high exit rates are leaks in the journey; they are the first place to look when improving the site (slow loading, unclear navigation, missing calls to action).

# ### Q7. Do buyers spend longer on product pages? (Kernel density estimate plot)
# 
# **Why a KDE plot?** Overlaid histograms of two groups of very different size are hard to compare. A KDE draws a smooth curve of each distribution and, with `common_norm=False`, scales each curve to an area of 1, so the **shapes** of the buyer and non-buyer distributions can be compared fairly even though there are about five times more non-buyers. The log-transformed duration is used and the axis is relabelled in minutes.
# 
# **What the code does.** Draws filled, overlapping KDE curves for each outcome, adds a dashed vertical line at each group's median, and converts the x-axis ticks from log seconds back into readable time.

# In[31]:


TIME_TICKS = [0, 60, 300, 900, 1800, 3600, 7200]
TIME_LABELS = ["0", "1m", "5m", "15m", "30m", "1h", "2h"]

def g07_product_time_kde(ax, data):
    # Q7: shape of time spent on product pages, buyers vs non-buyers (each curve area = 1)
    sns.kdeplot(data=data, x="product_duration_log", hue="outcome", fill=True, common_norm=False,
                palette=OUTCOME_COLORS, alpha=0.45, linewidth=1.5, ax=ax, warn_singular=False)
    med = data.groupby("outcome", observed=True)["product_duration_log"].median()
    for k, v in med.items():
        ax.axvline(v, color=OUTCOME_COLORS[k], ls="--", lw=1.4)
    ax.set_xticks(np.log1p(TIME_TICKS)); ax.set_xticklabels(TIME_LABELS)
    ax.set_xlabel("Time on product pages (log scale)"); ax.set_ylabel("Density")
    leg = ax.get_legend()
    if leg is not None:
        leg.set_title("")
    ax.set_title("Q7  Time on product pages by outcome (dashed = median)")
    return data.groupby("outcome", observed=True)["product_duration"].median().div(60).to_frame("median minutes")

fig, ax = plt.subplots(figsize=(9, 5))
q7_tbl = g07_product_time_kde(ax, df)
show(fig)
display(q7_tbl.round(1))


# **Interpretation (Q7).** The buyer curve (teal) is **shifted clearly to the right**: the median buyer spends about **18.5 minutes** on product pages against about **9 minutes** for non-buyers, roughly double. The non-buyer curve also has a visible bump at zero, the sessions that left without timing any product page. Longer engagement does not *cause* a purchase on its own, but it is a strong signal of intent. **Business implication:** sessions with growing product time are good candidates for timely nudges (free-delivery thresholds, limited-time offers, live chat).

# ### Q8. How do bounce rate and exit rate relate to each other and to buying? (Scatter plot with colour by outcome)
# 
# **Why a scatter plot?** The question is about the **relationship between two continuous variables** and how a third (outcome) is distributed across that relationship. A scatter plot shows every session as a point; colouring by outcome reveals where buyers cluster. A dashed diagonal marks bounce = exit, because by definition a bounce is also an exit, so the exit rate should normally be at least as high as the bounce rate and most points should lie on or above it.
# 
# **What the code does.** Plots non-buyers first in grey and buyers on top in teal (so the smaller group stays visible), uses transparency to handle over-plotting, adds the diagonal reference line and reports the correlation between the two rates.

# In[32]:


def g08_bounce_exit_scatter(ax, data):
    # Q8: relationship between bounce and exit rate, coloured by outcome
    for k in ["No purchase", "Purchase"]:
        s = data[data["outcome"] == k]
        ax.scatter(s["bounce_rate"], s["exit_rate"], s=9, alpha=0.35 if k == "No purchase" else 0.6,
                   color=OUTCOME_COLORS[k], label=k, edgecolors="none")
    ax.plot([0, 0.2], [0, 0.2], ls="--", color=NAVY, lw=1, label="bounce = exit")
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(mtick.MultipleLocator(0.05))
        axis.set_major_formatter(mtick.PercentFormatter(xmax=1, decimals=0))
    ax.set_xlabel("Bounce rate"); ax.set_ylabel("Exit rate"); ax.legend(fontsize=8, markerscale=2)
    r = data["bounce_rate"].corr(data["exit_rate"])
    ax.set_title(f"Q8  Bounce vs exit rate (Pearson r = {r:.2f})")
    zone = data.assign(low_exit=data["exit_rate"] < 0.025)
    return conv_table(zone, "low_exit").rename(index={True: "exit rate < 2.5%", False: "exit rate >= 2.5%"})

fig, ax = plt.subplots(figsize=(7.5, 6))
q8_tbl = g08_bounce_exit_scatter(ax, df)
show(fig)
display(q8_tbl.round(2))


# **Interpretation (Q8).** The two rates are **strongly positively related** (Pearson r about 0.90): pages that people leave immediately are also pages where visits end. Most points lie on or above the diagonal, as expected, with a cluster at the top-right corner (20%, 20%) formed by single-page visits. The teal buyer points are concentrated in the **bottom-left corner** (low bounce, low exit). Sessions with an exit rate below 2.5% convert at roughly three times the rate of the others (see table). Because the two rates carry largely the same information, a model or dashboard needs only one of them as a headline metric; exit rate is the more useful because it varies more across sessions.

# ### Q9. Which features move together, and which move with purchase? (Spearman correlation heatmap)
# 
# **Why a correlation heatmap?** It summarises the pairwise relationships between many variables in one view, so redundant features (strongly correlated with each other) and features related to the target can be spotted at once. **Spearman** (rank) correlation is used instead of Pearson because the features are heavily skewed and zero-inflated (Section 3.5); Spearman measures monotonic relationships and is not distorted by extreme values. Only the lower triangle is shown, because the matrix is symmetric.
# 
# **What the code does.** Selects eleven behavioural features plus `revenue` (as 0/1), computes the Spearman matrix, masks the upper triangle and draws an annotated heatmap with a diverging colour map centred on zero (red = positive, blue = negative).

# In[33]:


CORR_COLS = ["admin_pages", "info_pages", "product_pages", "product_duration", "avg_time_per_page",
             "product_focus", "bounce_rate", "exit_rate", "page_value", "special_day", "revenue"]

def g09_spearman_heatmap(ax, data):
    # Q9: Spearman rank correlations (robust to skew), lower triangle only
    corr = data[CORR_COLS].assign(revenue=data["revenue"].astype(int)).corr(method="spearman")
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap="vlag", center=0, vmin=-1, vmax=1,
                linewidths=0.4, annot_kws={"fontsize": 7}, cbar_kws={"label": "Spearman rho", "shrink": 0.8}, ax=ax)
    ax.tick_params(axis="x", rotation=45, labelsize=8); ax.tick_params(axis="y", labelsize=8)
    for lbl in ax.get_xticklabels():
        lbl.set_ha("right")
    ax.set_title("Q9  Spearman correlation between features and purchase")
    return corr["revenue"].drop("revenue").sort_values(ascending=False).to_frame("rho with revenue")

fig, ax = plt.subplots(figsize=(9.5, 7.5))
q9_tbl = g09_spearman_heatmap(ax, df)
show(fig)
display(q9_tbl.round(3))


# **Interpretation (Q9).** **Page value has by far the strongest rank correlation with purchase (rho = 0.63)**; no other feature comes close. The engagement features follow with weak positive correlations (product duration 0.21, product pages 0.19, admin pages 0.16), and **exit rate is the strongest negative signal (-0.25)**. Special day is weakly negative (-0.09), consistent with Q11.
# 
# The matrix also reveals **redundancy between features**: product pages and product duration are very strongly correlated (0.88), bounce and exit rate are moderately correlated (0.59 in rank terms), and product focus is strongly negative with admin pages (-0.85) because it is partly built from them. In a predictive model only one feature from each of these pairs would be needed. Correlation does not prove causation: page value is partly defined by past transactions, so its link to purchase is partly built in (see Limitations).

# ### Q10. Which traffic sources convert best? (Lollipop chart)
# 
# **Why a lollipop chart?** It is a cleaner version of a bar chart for comparing many categories against a reference value. Each "stick" starts at the overall conversion rate, so sources above average stick out to the right and sources below average to the left. The size of each dot shows how many sessions the source brings, so a high rate from a tiny source is visibly less important than a high rate from a large source.
# 
# **What the code does.** Computes conversion by grouped traffic type, sorts the sources by rate, draws a horizontal line from the overall average to each source's rate, and draws a dot scaled by session volume, coloured teal (above average) or grey (below).

# In[34]:


def g10_traffic_lollipop(ax, data):
    # Q10: conversion % per traffic source vs the overall average; dot size = sessions
    t = conv_table(data, "traffic_type").sort_values("conversion_pct")
    overall = data["revenue"].mean() * 100
    y = np.arange(len(t))
    colors = [TEAL if v >= overall else GREY for v in t["conversion_pct"]]
    ax.hlines(y, overall, t["conversion_pct"], color=colors, lw=2)
    ax.scatter(t["conversion_pct"], y, s=20 + t["sessions"] / t["sessions"].max() * 380,
               color=colors, edgecolor="white", zorder=3)
    ax.axvline(overall, color=RED, ls="--", lw=1)
    for yi, (conv, n) in enumerate(zip(t["conversion_pct"], t["sessions"])):
        ax.text(conv + 1.0, yi, f"{conv:.0f}%  (n={n:,})", va="center", fontsize=7.5)
    ax.set_yticks(y); ax.set_yticklabels(t.index.astype(str), fontsize=8)
    ax.set_xlim(0, t["conversion_pct"].max() + 14)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_xlabel("Conversion %  (red line = overall average, dot size = sessions)")
    ax.set_title("Q10  Conversion % by traffic source")
    return t.sort_values("sessions", ascending=False)

fig, ax = plt.subplots(figsize=(8.5, 6))
q10_tbl = g10_traffic_lollipop(ax, df)
show(fig)
display(q10_tbl.round(2))


# **Interpretation (Q10).** Traffic source makes a **large difference**: conversion ranges from about **6% (Traffic 13) to about 28% (Traffic 8)**, more than a four-fold gap.
# 
# * **Traffic 2 is the most valuable source**: it is the largest (3,911 sessions) *and* converts well above average (about 22%), delivering 847 of the 1,908 purchases.
# * **Traffic 1 and Traffic 3 are large but weak** (about 11% and 9% on over 4,400 sessions combined). They bring volume without buyers.
# * **Traffic 8, 20, 5 and 10 are small but high-converting** (20% to 28%), so they are candidates for more investment.
# * Traffic 13 converts worst (about 6% on 728 sessions).
# 
# Because the codes are anonymised, the sources cannot be named, but the business would map them to its own channels (search, social, email, adverts). **Business implication:** shift budget towards Traffic 2 and the small high-converting sources, and review the targeting of Traffic 1, 3 and 13.

# ### Q11. Does being close to a special day increase buying? (Point plot with 95% confidence intervals)
# 
# **Why a point plot with confidence intervals?** `special_day` is an **ordered** variable with six levels (0 = no special day nearby, up to 1 = the closest day). A point plot connects the levels in order, which emphasises the trend. Because the groups near a special day are small (150 to 350 sessions), the 95% bootstrap confidence intervals are essential: they show how certain each estimate is, so a reader does not over-interpret noise.
# 
# **What the code does.** Converts `revenue` to a 0/100 scale so the mean is directly a percentage, draws `sns.pointplot` with bootstrapped 95% intervals (fixed seed), adds the overall-average line and writes the group size under each tick label.

# In[35]:


def g11_special_day_points(ax, data):
    # Q11: conversion % by closeness to a special day, with bootstrap 95% CIs
    tmp = data.assign(conv=data["revenue"].astype(int) * 100)
    sns.pointplot(data=tmp, x="special_day", y="conv", errorbar=("ci", 95), n_boot=1000, seed=SEED,
                  color=NAVY, markers="o", capsize=0.15, ax=ax)
    overall = data["revenue"].mean() * 100
    ax.axhline(overall, color=RED, ls="--", lw=1)
    t = conv_table(data, "special_day")
    ax.set_xticks(range(len(t)))
    ax.set_xticklabels([f"{k:g}\n(n={n:,})" for k, n in zip(t.index, t["sessions"])], fontsize=8)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_xlabel("Closeness to a special day (0 = none, 1 = the day itself)"); ax.set_ylabel("Conversion %")
    ax.set_title("Q11  Conversion % by closeness to a special day (95% CI)")
    return t

fig, ax = plt.subplots(figsize=(8.5, 5))
q11_tbl = g11_special_day_points(ax, df)
show(fig)
display(q11_tbl.round(2).T)


# **Interpretation (Q11).** The result is the **opposite of what many retailers would expect**. Sessions on ordinary days (special_day = 0) convert at about 16.7%, but every level close to a special day converts lower, between roughly 3% and 8%, and the confidence intervals of those levels sit well below the ordinary-day estimate. Visitors in the run-up to Valentine's Day or Mother's Day appear to browse for ideas and compare gifts without completing the purchase in that session (possibly buying later, in a shop or on another site). Part of the effect may also be seasonal, because the special-day sessions fall mainly in February and May, which are low-conversion months (Q2). **Business implication:** special-day traffic is an opportunity that is currently being lost; gift guides, delivery-date guarantees and reminder emails could convert this browsing interest.

# ### Q12. How strongly does page value predict purchase? (Binned bar chart with volume labels)
# 
# **Why a binned bar chart?** `page_value` is extremely zero-inflated: most sessions have 0 and the rest spread over a long tail. A scatter or histogram would hide the relationship. Grouping page value into meaningful bands and showing the **conversion rate of each band** turns it into a clear, monotonic story. The session count on each bar shows how much traffic sits in each band.
# 
# **What the code does.** Cuts `page_value` into six bands (0, 0 to 10, 10 to 25, 25 to 50, 50 to 100, over 100), computes conversion per band with `conv_table()`, draws bars shaded from light to dark teal and labels each bar with its rate and volume.

# In[36]:


PV_BINS = [-0.001, 0, 10, 25, 50, 100, np.inf]
PV_LABELS = ["0", "0-10", "10-25", "25-50", "50-100", ">100"]

def g12_page_value_bands(ax, data):
    # Q12: conversion % by page-value band, volume written on each bar
    tmp = data.assign(pv_band=pd.cut(data["page_value"], PV_BINS, labels=PV_LABELS))
    t = conv_table(tmp, "pv_band")
    shades = sns.light_palette(TEAL, n_colors=len(t) + 2)[2:]
    bars = ax.bar(t.index.astype(str), t["conversion_pct"], color=shades, edgecolor=NAVY, linewidth=0.5)
    for b, conv, n in zip(bars, t["conversion_pct"], t["sessions"]):
        ax.text(b.get_x() + b.get_width() / 2, conv + 1.5, f"{conv:.0f}%\nn={n:,}", ha="center", fontsize=8)
    ax.axhline(data["revenue"].mean() * 100, color=RED, ls="--", lw=1)
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_xlabel("Page value band"); ax.set_ylabel("Conversion %")
    ax.set_title("Q12  Conversion % by page value band")
    return t

fig, ax = plt.subplots(figsize=(8.5, 5))
q12_tbl = g12_page_value_bands(ax, df)
show(fig)
display(q12_tbl.round(2).T)


# **Interpretation (Q12).** The relationship is **steep and monotonic**. Sessions with a page value of 0 convert at only **3.9%**, while every positive band converts far above the 15.6% average: **38% for 0 to 10, 55% for 10 to 25, 70% for 25 to 50, 80% for 50 to 100 and 87% above 100**. Simply having any page value multiplies the chance of purchase almost ten-fold.
# 
# At the same time, **9,475 sessions (78%) never reach a valued page**, and they still contain 370 purchases. **Business implication:** the most powerful lever is getting more visitors onto the pages that historically lead to sales (bestsellers, featured products, offer pages) early in the visit. Page value should be read as a strong *signal* of intent rather than a pure cause, because it is calculated from pages that preceded earlier transactions.

# ### Q13. Where do sessions drop out on the path to purchase? (Funnel chart)
# 
# **Why a funnel chart?** Conversion is a **sequence of steps**, and a funnel shows how many sessions survive each step and where the biggest losses happen. Each bar is centred so the chart narrows like a funnel; labels show the count, the share of all sessions and the share of the previous step that continued.
# 
# **Funnel definition (nested: each stage keeps only sessions that passed the previous stage):**
# 
# 1. **All sessions**
# 2. **Browsed products**: viewed at least one product page
# 3. **Engaged browsing**: viewed at least 10 product pages
# 4. **Reached a valued page**: page value above 0 (a page linked to previous purchases)
# 5. **Purchased**
# 
# **What the code does.** Applies the stage conditions cumulatively, counts the sessions at each stage, draws centred horizontal bars and annotates them.

# In[37]:


def g13_purchase_funnel(ax, data):
    # Q13: nested funnel; every stage keeps only sessions that passed all earlier stages
    stages = [
        ("All sessions", pd.Series(True, index=data.index)),
        ("Browsed products (>=1 product page)", data["product_pages"] >= 1),
        ("Engaged browsing (>=10 product pages)", data["product_pages"] >= 10),
        ("Reached a valued page (page value > 0)", data["page_value"] > 0),
        ("Purchased", data["revenue"]),
    ]
    keep = pd.Series(True, index=data.index)
    rows = []
    for name, cond in stages:
        keep = keep & cond
        rows.append((name, int(keep.sum())))
    f = pd.DataFrame(rows, columns=["stage", "sessions"])
    f["% of all"] = f["sessions"] / f["sessions"].iloc[0] * 100
    f["% of previous"] = f["sessions"] / f["sessions"].shift(1) * 100
    colors = [NAVY, "#2f5d7c", "#3b7f8f", TEAL, AMBER]
    y = np.arange(len(f))[::-1]
    top = f["sessions"].iloc[0]
    ax.barh(y, f["sessions"], left=-f["sessions"] / 2, color=colors, height=0.75)
    for yi, (_, r) in zip(y, f.iterrows()):
        prev = "" if np.isnan(r["% of previous"]) else f"\n{r['% of previous']:.0f}% of previous stage"
        # labels sit to the right of each bar so they stay readable when the bar is narrow
        ax.text(r["sessions"] / 2 + top * 0.02, yi, f"{r['sessions']:,} ({r['% of all']:.1f}% of all){prev}",
                ha="left", va="center", color=NAVY, fontsize=8, fontweight="bold")
    ax.set_xlim(-top / 2 - top * 0.02, top / 2 + top * 0.55)
    ax.set_yticks(y); ax.set_yticklabels(f["stage"], fontsize=8)
    ax.set_xticks([]); ax.grid(False)
    for side in ["top", "right", "bottom"]:
        ax.spines[side].set_visible(False)
    ax.set_title("Q13  Purchase-path funnel")
    return f.set_index("stage")

fig, ax = plt.subplots(figsize=(10, 5))
q13_tbl = g13_purchase_funnel(ax, df)
show(fig)
display(q13_tbl.round(1))


# **Interpretation (Q13).** Almost every session (99.7%) views at least one product page, and about 70% of those go on to view 10 or more. **The biggest drop happens at the next step: only 30% of engaged browsers reach a page with positive page value.** Once they do, more than half of them (55%) complete a purchase.
# 
# The funnel therefore shows **where to act**: visitors are not leaving because the site fails to attract them to products, but because their browsing does not lead them to the pages that convert. Improving navigation towards high-value pages (recommendations, bestseller lists, clearer calls to action) addresses the largest leak. Note that because the funnel is strictly nested, it counts 1,394 of the 1,908 purchases; the remaining purchases took a shorter path (fewer than 10 product pages or no valued page).

# ### Q14. Which features carry the most information about purchase? (Ranked mutual-information bar chart)
# 
# **Why mutual information?** Correlation (Q9) only captures *monotonic* relationships between numeric variables. **Mutual information (MI)** measures how much knowing a feature reduces uncertainty about the outcome, captures non-linear relationships and works for categorical features such as month and traffic type. Ranking every feature by MI therefore gives one fair league table of "what matters most", combining behavioural and contextual variables. A ranked horizontal bar chart is the clearest way to show a league table.
# 
# **What the code does.**
# 
# 1. Builds a feature matrix of nine behavioural measures and seven contextual variables; categorical variables are converted to integer codes and flagged as *discrete* so MI treats them correctly.
# 2. Runs `mutual_info_classif` with a fixed `random_state` (the estimator uses nearest neighbours, so the seed keeps the result reproducible).
# 3. Draws the features sorted by MI, highlighting the top three in teal.

# In[38]:


MI_NUMERIC = ["page_value", "exit_rate", "bounce_rate", "product_pages", "product_duration",
              "admin_pages", "admin_duration", "info_pages", "info_duration"]
MI_CATEG = ["month", "visitor_type", "traffic_type", "region", "browser", "os", "weekend"]

def compute_mi(data):
    X = data[MI_NUMERIC].astype(float).copy()
    for c in MI_CATEG:
        X[c] = data[c].astype("category").cat.codes if c != "weekend" else data[c].astype(int)
    discrete = [c in MI_CATEG for c in X.columns]
    mi = mutual_info_classif(X, data["revenue"].astype(int), discrete_features=discrete, random_state=SEED)
    return pd.Series(mi, index=X.columns).sort_values()

def g14_mutual_info(ax, data, mi=None):
    # Q14: mutual information between each feature and purchase (higher = more informative)
    mi = compute_mi(data) if mi is None else mi
    colors = [TEAL if i >= len(mi) - 3 else GREY for i in range(len(mi))]
    ax.barh(mi.index, mi.values, color=colors)
    for yi, v in enumerate(mi.values):
        ax.text(v + mi.max() * 0.01, yi, f"{v:.3f}", va="center", fontsize=7.5)
    ax.set_xlim(0, mi.max() * 1.15)
    ax.tick_params(axis="y", labelsize=8)
    ax.set_xlabel("Mutual information with purchase (nats)")
    ax.set_title("Q14  Information each feature carries about purchase")
    return mi.sort_values(ascending=False).to_frame("mutual information")

MI_SCORES = compute_mi(df)                 # computed once and reused in Dashboard 4
fig, ax = plt.subplots(figsize=(8.5, 6))
q14_tbl = g14_mutual_info(ax, df, MI_SCORES)
show(fig)
display(q14_tbl.round(4))


# **Interpretation (Q14).** **Page value dominates (MI about 0.163)**, almost four times the next feature. It is followed by **exit rate (0.043)**, **product-page duration (0.032)** and **product pages (0.026)**: the behavioural signals already seen in Dashboard 2. The most informative *contextual* variables are **month (0.015)** and **traffic type (0.014)**, confirming Q2 and Q10. Visitor type carries some information (0.005), while **browser, region and weekend carry essentially none (0.000)**.
# 
# This ranking agrees with the correlation analysis (Q9) and adds categorical variables to the comparison. Three methods now point to the same conclusion, which makes it robust: **what visitors do and see on the site matters far more than who they are or where they are**.

# ### Q15. Is conversion driven by one region? (Error-bar chart with Wilson 95% confidence intervals)
# 
# **Why an error-bar chart?** Comparing raw conversion rates across regions can be misleading because the regions differ greatly in size: a small region can show an extreme rate by chance. Showing each region's rate **with a 95% confidence interval** makes the uncertainty visible. The **Wilson score interval** is used because it remains accurate for proportions in smaller groups, unlike the simple normal approximation (Wilson, 1927). If the intervals overlap heavily with the overall rate, the regions do not genuinely differ.
# 
# **What the code does.** Defines a `wilson_ci()` function, computes each region's conversion and interval, and plots points with error bars plus a shaded band showing the overall rate's own interval.

# In[39]:


def wilson_ci(k, n, z=1.96):
    # Wilson score interval for a proportion k/n (returned in %)
    p = k / n
    denom = 1 + z ** 2 / n
    centre = (p + z ** 2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / denom
    return (centre - half) * 100, (centre + half) * 100

def g15_region_ci(ax, data):
    # Q15: conversion % by region with Wilson 95% CIs; shaded band = overall CI
    t = conv_table(data, "region")
    t["ci_low"], t["ci_high"] = wilson_ci(t["purchases"], t["sessions"])
    x = np.arange(len(t))
    lo, hi = wilson_ci(data["revenue"].sum(), len(data))
    ax.axhspan(lo, hi, color=RED, alpha=0.12, label="overall 95% CI")
    ax.axhline(data["revenue"].mean() * 100, color=RED, ls="--", lw=1)
    ax.errorbar(x, t["conversion_pct"], yerr=[t["conversion_pct"] - t["ci_low"], t["ci_high"] - t["conversion_pct"]],
                fmt="o", color=NAVY, ecolor=GREY, elinewidth=2, capsize=4, label="region rate (95% CI)")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{r}\n(n={n:,})" for r, n in zip(t.index.astype(str), t["sessions"])], fontsize=7.5)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_ylabel("Conversion %"); ax.legend(fontsize=8, loc="upper right")
    ax.set_title("Q15  Conversion % by region with Wilson 95% intervals")
    return t

fig, ax = plt.subplots(figsize=(10, 5))
q15_tbl = g15_region_ci(ax, df)
show(fig)
display(q15_tbl.round(2))


# **Interpretation (Q15).** Regional conversion rates range only from **13.0% (Region 8) to 17.0% (Region 9)**, and **every region's 95% interval overlaps the overall rate**. The apparent differences are therefore consistent with random variation: no region converts genuinely better or worse than the others. Region 1 is by far the largest (4,714 sessions), so its interval is the narrowest, while small regions such as 5 and 9 have wide intervals because they contain few sessions. This agrees with Q14, where region carries no information about purchase. **Business implication:** geographic targeting is unlikely to improve conversion; effort is better spent on timing, traffic source and on-site experience.

# ### 10.16 Summary of the fifteen answers
# 
# | Q | Short answer |
# |---|---|
# | Q1 | About 15.6% of sessions buy; this is the baseline for every comparison. |
# | Q2 | November is the best month (high volume and about 25% conversion); May is busy but converts poorly. |
# | Q3 | New visitors convert at about 25%, close to double the rate of returning visitors (about 14%). |
# | Q4 | The new-versus-returning gap holds in almost every month. |
# | Q5 | Buyers view far more product pages, in every visitor group. |
# | Q6 | Buyers have much lower exit and bounce rates. |
# | Q7 | Buyers spend about twice as long on product pages. |
# | Q8 | Bounce and exit rates are almost interchangeable; buyers cluster at low values of both. |
# | Q9 | Page value has by far the strongest rank correlation with purchase. |
# | Q10 | A few traffic sources convert far above average; the biggest sources differ strongly in quality. |
# | Q11 | Sessions close to special days convert *less*, not more. |
# | Q12 | Conversion rises steeply with page value. |
# | Q13 | The biggest loss in the funnel happens before visitors reach a valued page. |
# | Q14 | Page value is the most informative feature, followed by engagement and timing variables. |
# | Q15 | No region drives conversion; regional differences are within statistical noise. |

# # PART C: PYTHON DASHBOARDS
# 
# ## 11. Four themed dashboards
# 
# **Purpose.** A dashboard brings related charts together so that a manager can see one part of the story on a single screen. The fifteen charts from Part B are organised into **four dashboards**, each built around one theme and ending with a one-line key takeaway. A KPI panel opens the first dashboard to give the headline numbers.
# 
# | Dashboard | Theme | Charts | Business question |
# |---|---|---|---|
# | **D1** | Overview and audience | KPI panel, Q1, Q2, Q3 | Context for all BQs |
# | **D2** | On-site behaviour of buyers vs non-buyers | Q5, Q6, Q7, Q8 | BQ1 |
# | **D3** | Timing and audience segments | Q4, Q10, Q11, Q15 | BQ2, BQ3 |
# | **D4** | Conversion drivers and the purchase path | Q9, Q12, Q13, Q14 | BQ1 |
# 
# **Design choices.**
# 
# * **2 × 2 grid** on a landscape canvas (16:10), which fits a slide or a screen and keeps each chart large enough to read.
# * **Same colour meaning everywhere** (teal = purchase, grey = no purchase, red dashed = overall average).
# * **Reading order**: the most important chart of each dashboard sits top left, where the eye starts.
# * **Key takeaway** printed at the bottom of each dashboard so the message is not left to the reader to guess.
# 
# **What the code does.**
# 
# 1. `kpi_panel()` draws the headline numbers as a text panel.
# 2. `build_dashboard()` creates a 2 × 2 grid, calls the four chart functions on the four axes, adds the dashboard title and takeaway, saves the figure as a PNG and returns it.
# 3. The four dashboards are built, displayed and finally saved together into one PDF (`Task1_Python_Dashboards.pdf`).

# In[40]:


def kpi_panel(ax, data):
    # Headline KPIs for Dashboard 1 (text panel)
    ax.axis("off")
    kpis = [
        ("Sessions analysed", f"{len(data):,}"),
        ("Purchases", f"{int(data['revenue'].sum()):,}"),
        ("Conversion rate", f"{data['revenue'].mean():.1%}"),
        ("Median product pages", f"{data['product_pages'].median():.0f}"),
        ("Median product time", f"{data['product_duration'].median() / 60:.1f} min"),
        ("Sessions with page value > 0", f"{data['has_page_value'].mean():.1%}"),
        ("Duplicates removed / missing cells", f"{len(df_raw) - len(df)} / {int(df.isna().sum().sum())}"),
    ]
    ax.set_title("Key performance indicators (clean data)")
    for i, (label, value) in enumerate(kpis):
        y = 0.92 - i * 0.135
        ax.add_patch(plt.Rectangle((0.02, y - 0.055), 0.96, 0.11, transform=ax.transAxes,
                                   color=LIGHT if i % 2 else "white", zorder=0))
        ax.text(0.05, y, label, transform=ax.transAxes, va="center", fontsize=10.5, color=NAVY)
        ax.text(0.95, y, value, transform=ax.transAxes, va="center", ha="right", fontsize=12,
                fontweight="bold", color=TEAL if i == 2 else NAVY)

def build_dashboard(title, panels, takeaway, filename, data=df):
    # 2x2 dashboard: `panels` is a list of four functions f(ax, data)
    fig = plt.figure(figsize=(18, 11.25))
    gs = GridSpec(2, 2, figure=fig, hspace=0.45, wspace=0.24, left=0.06, right=0.96, top=0.90, bottom=0.12)
    for i, func in enumerate(panels):
        ax = fig.add_subplot(gs[i // 2, i % 2])
        func(ax, data)
    fig.suptitle(title, fontsize=18, fontweight="bold", color=NAVY)
    fig.text(0.5, 0.01, "Key takeaway: " + takeaway, ha="center", fontsize=12, style="italic",
             color="white", bbox=dict(boxstyle="round,pad=0.5", facecolor=NAVY, edgecolor="none"))
    fig.savefig(filename, dpi=150, bbox_inches="tight")
    return fig

DASHBOARD_FIGS = []


# ### Dashboard 1: Overview and audience
# 
# **What it shows.** The headline KPIs, the overall conversion split (Q1), the monthly pattern of volume and conversion (Q2) and the visitor mix (Q3). This dashboard sets the scene: how big the business is, how often visitors buy, when they come and who they are.

# In[41]:


fig_d1 = build_dashboard(
    "Dashboard 1  |  Overview and Audience",
    [kpi_panel, g01_conversion_donut, g02_month_combo, g03_visitor_stack],
    f"only {OVERALL:.1f}% of sessions buy; November is the peak month and new visitors convert far better than returning ones.",
    "dashboard_1_overview.png")
DASHBOARD_FIGS.append(fig_d1); plt.show()


# **Reading the dashboard.** Start with the KPI panel (top left) for scale: about 12,200 sessions and 1,900 purchases. The donut confirms the 15.6% baseline. The monthly chart shows that the busiest months are not the best-converting ones, and the visitor chart shows that the large returning group under-performs the smaller new-visitor group.

# ### Dashboard 2: On-site behaviour of buyers and non-buyers (BQ1)
# 
# **What it shows.** Four views of *how* buyers behave differently: depth of product browsing (Q5), bounce and exit rates (Q6), time on product pages (Q7) and the bounce-exit relationship (Q8).

# In[42]:


fig_d2 = build_dashboard(
    "Dashboard 2  |  On-site Behaviour: Buyers vs Non-buyers (BQ1)",
    [g05_product_pages_violin, g06_rates_box, g07_product_time_kde, g08_bounce_exit_scatter],
    "buyers browse deeper, stay about twice as long on product pages and rarely exit early; low exit rate is a strong buying signal.",
    "dashboard_2_behaviour.png")
DASHBOARD_FIGS.append(fig_d2); plt.show()


# **Reading the dashboard.** All four charts point the same way: teal (buyers) is consistently associated with *more* browsing, *longer* product time and *lower* exit and bounce rates. Together they describe the "engaged session" profile that marketing and UX teams should aim to create.

# ### Dashboard 3: Timing and audience segments (BQ2 and BQ3)
# 
# **What it shows.** When and from where buyers come: the visitor-by-month heatmap (Q4), traffic-source performance (Q10), the special-day effect (Q11) and regional differences with confidence intervals (Q15).

# In[43]:


fig_d3 = build_dashboard(
    "Dashboard 3  |  Timing and Audience Segments (BQ2, BQ3)",
    [g04_month_visitor_heatmap, g10_traffic_lollipop, g11_special_day_points, g15_region_ci],
    "season and traffic source matter, region does not; special-day traffic converts below average and is an untapped opportunity.",
    "dashboard_3_timing_segments.png")
DASHBOARD_FIGS.append(fig_d3); plt.show()


# **Reading the dashboard.** The heatmap and special-day chart describe *timing*: autumn is strong, and the weeks before special days are weak. The lollipop and region charts describe *audience*: traffic source makes a large difference, while region makes almost none once uncertainty is taken into account.

# ### Dashboard 4: Conversion drivers and the purchase path (BQ1)
# 
# **What it shows.** The analytical evidence for what drives purchase: the correlation matrix (Q9), conversion by page value band (Q12), the purchase funnel (Q13) and the mutual-information ranking (Q14).

# In[44]:


fig_d4 = build_dashboard(
    "Dashboard 4  |  Conversion Drivers and the Purchase Path (BQ1)",
    [g09_spearman_heatmap, g12_page_value_bands, g13_purchase_funnel,
     lambda ax, data: g14_mutual_info(ax, data, MI_SCORES)],
    "page value is the dominant driver; the biggest leak in the funnel is before visitors reach a valued page.",
    "dashboard_4_drivers.png")
DASHBOARD_FIGS.append(fig_d4); plt.show()


# **Reading the dashboard.** Three independent methods (rank correlation, binned conversion and mutual information) all identify page value as the strongest signal, which makes the conclusion robust rather than an artefact of one technique. The funnel then shows *where* the business loses customers, turning the analysis into a clear priority: help more browsers reach high-value pages.
# 
# ### 11.5 Save all four dashboards into one PDF
# 
# **What the code does.** Writes the four dashboard figures into a single multi-page PDF using `PdfPages`, then (in Colab only) offers the PDF for download. The individual PNG files were already saved by `build_dashboard()`.

# In[45]:


PDF_NAME = "Task1_Python_Dashboards.pdf"
with PdfPages(PDF_NAME) as pdf:
    for f in DASHBOARD_FIGS:
        pdf.savefig(f, bbox_inches="tight")
plt.close("all")
print(f"Saved {len(DASHBOARD_FIGS)} dashboards to {PDF_NAME}")
print("PNG files:", [p.name for p in sorted(Path('.').glob('dashboard_*.png'))])

if IN_COLAB:
    from google.colab import files
    files.download(PDF_NAME)


# # PART D: ROBUSTNESS AND DECISIONS
# 
# ## 12. Sensitivity analysis (BQ4)
# 
# **Purpose.** A good analysis should not depend on arbitrary processing choices. Three decisions made in Part A are revisited to check whether the headline conclusions change:
# 
# 1. **Removing the 125 duplicates** (Section 4.2).
# 2. **Capping outliers at the 99th percentile** (Section 4.7).
# 3. **Keeping the flagged anomaly sessions** (Section 4.6).
# 
# **What the code does.** Recomputes three headline measures (overall conversion, the strength of the page-value signal and the November conversion rate) under the alternative choices, using the untouched raw data where needed, and places them side by side.
# 
# **How to read it.** If the numbers barely move between scenarios, the conclusions are **robust** to these choices.

# In[46]:


df_raw_renamed = df_raw.rename(columns=RENAME_MAP)
any_flag = (df[["timing_gap_flag", "no_pageview_flag", "bounce_gt_exit_flag"]].sum(axis=1) > 0)
df_noflag = df[~any_flag]

def conv(frame):
    return frame["revenue"].mean() * 100

def pv_rho(frame, col="page_value"):
    return frame[col].corr(frame["revenue"].astype(int), method="spearman")

sens = pd.DataFrame([
    ("Overall conversion %", conv(df_raw_renamed), conv(df), conv(df_noflag)),
    ("Spearman rho(page value, purchase)", pv_rho(df_raw_renamed), pv_rho(df, "page_value_capped"), pv_rho(df_noflag)),
    ("November conversion %", conv(df_raw_renamed[df_raw_renamed["month"] == "Nov"]),
     conv(df[df["month"] == "Nov"]), conv(df_noflag[df_noflag["month"] == "Nov"])),
    ("New-visitor conversion %", conv(df_raw_renamed[df_raw_renamed["visitor_type"] == "New_Visitor"]),
     conv(df[df["visitor_type"] == "New"]), conv(df_noflag[df_noflag["visitor_type"] == "New"])),
], columns=["Measure", "Raw (duplicates kept, no capping)", "Delivered clean data", "Clean data, flagged sessions removed"])
display(sens.set_index("Measure").round(3))
print(f"Sessions in each scenario: raw {len(df_raw_renamed):,} | clean {len(df):,} | clean without flagged {len(df_noflag):,}")


# **Interpretation.** The conclusions are **robust**. Removing the 125 duplicates raises overall conversion by only 0.16 percentage points (15.47% to 15.63%), and removing the 1,125 flagged sessions raises it by a further 0.6 points (to 16.26%), which is expected because flagged sessions are low-engagement visits. The page-value signal is unchanged in every scenario (Spearman rho about 0.63, which is also unaffected by capping because rank correlation ignores the size of extreme values). The November peak (about 25% to 26%) and the new-visitor advantage (about 25%) also hold in all three scenarios. **None of the business conclusions depends on these processing choices.**

# ## 13. Analytical decision log and executive challenge
# 
# ### 13.1 Decision log
# 
# **Purpose.** Record the key processing decisions in a "what I found / what I changed / why" format, so that every change to the data can be traced to evidence. This log is the summary a reviewer would read first.

# In[47]:


decision_log = pd.DataFrame([
    ("125 exact duplicate sessions; none are purchases and nearly all show zero time",
     "Removed them; kept the raw copy for the sensitivity check",
     "They are logging artefacts that would deflate the conversion rate"),
    ("No missing values, but future extracts might contain gaps",
     "Added a median / 'Unknown' safety net and tested KNN and MICE on simulated gaps",
     "Proves the pipeline is robust and the choice of imputer is defensible"),
    ("Engagement features with skewness up to about 7; tail sessions convert MORE",
     "Capped at the 99th percentile and log-transformed into new columns; no rows deleted",
     "Deleting outliers would remove the most valuable customers"),
    ("OS, browser, region and traffic stored as integer codes",
     "Converted to named categories; levels under 1% grouped as 'Other'",
     "Averaging codes is meaningless; rare levels give unstable rates and cluttered filters"),
    ("'June' written in full while other months use three letters",
     "Standardised to 'Jun'; month made an ordered category; quarter added",
     "Charts follow calendar order and labels are consistent"),
    ("Timing gaps, zero-page sessions and bounce > exit cases",
     "Kept and flagged with 0/1 columns",
     "Plausible behaviour; flags allow inclusion or exclusion in the sensitivity test and the app"),
    ("Features on very different scales",
     "Standardised and normalised copies of the log features in separate frames",
     "Ready for modelling while the dashboard keeps readable units"),
], columns=["What I found", "What I changed", "Why"])
display(Markdown(md_table(decision_log)))


# ### 13.2 Executive challenge
# 
# **The challenge.** *"Management believes that conversion is driven by one region. Test this."*
# 
# **Approach.** Compare each region's conversion with the overall rate, using the Wilson confidence intervals from Q15, and count how many regions are statistically distinguishable from the overall rate (their interval does not include it).

# In[48]:


by_region = q15_tbl.copy()
by_region["differs from overall?"] = np.where(
    (by_region["ci_low"] > OVERALL) | (by_region["ci_high"] < OVERALL), "Yes", "No")
display(by_region[["sessions", "purchases", "conversion_pct", "ci_low", "ci_high", "differs from overall?"]]
        .sort_values("conversion_pct", ascending=False).round(2))
spread = by_region["conversion_pct"].max() - by_region["conversion_pct"].min()
n_diff = int((by_region["differs from overall?"] == "Yes").sum())
print(f"Conversion ranges from {by_region['conversion_pct'].min():.1f}% to {by_region['conversion_pct'].max():.1f}% "
      f"(spread {spread:.1f} percentage points). Regions statistically different from the overall rate: {n_diff} of {len(by_region)}.")


# **Answer to management.** **The belief is not supported.** Conversion varies only from 13.0% to 17.0% across the nine regions (a spread of 4 percentage points), and **none of the nine regions is statistically different from the overall rate** of 15.6%: every Wilson 95% interval contains it. Mutual information for region is also effectively zero (Q14). By contrast, page value moves conversion from about 4% to over 80% (Q12), month moves it from about 2% to 25% (Q2) and traffic source from about 6% to 28% (Q10). **Recommendation to management:** do not allocate budget by region; focus on the drivers that genuinely matter, namely leading visitors to high-value pages, seasonal timing and the best-converting traffic sources.

# # PART E: STREAMLIT APPLICATION
# 
# ## 14. Writing, testing and launching the Streamlit app
# 
# ### 14.0 Why a Streamlit app, and why inside the notebook?
# 
# The static dashboards in Part C answer pre-defined questions. A manager will usually want to ask follow-up questions: *"What does this look like for new visitors only?"*, *"How did November traffic from source 2 behave?"* **Streamlit** turns the same analysis into an interactive web application with filters, without any HTML or JavaScript.
# 
# As required, there is **no separate `.py` file in the submission**. The application code lives in the next code cell. The `%%writefile` command writes that cell to a temporary `app.py` file in the Colab session at run time, and the following cells test and launch it. Anyone who runs this notebook therefore recreates the app automatically.
# 
# **Architecture.**
# 
# ```
# online_shoppers_intention.csv  --(Part A cleaning)-->  online_shoppers_clean.csv
#                                                               |
#                                           app.py (written by %%writefile below)
#                                                               |
#                       sidebar filters -> filtered DataFrame -> KPIs + 4 dashboard tabs + data tab
# ```
# 
# The app reads the **clean** CSV exported in Section 8, so it never repeats the cleaning and always shows exactly the same data as the notebook.
# 
# ### 14.1 The application code
# 
# **What the code does (overview).**
# 
# 1. **Page set-up and data loading.** `st.set_page_config` creates a wide layout. `load_data()` reads the clean CSV, restores the calendar order of months and the category order of visitor types, and is wrapped in `@st.cache_data` so the file is read only once.
# 2. **Sidebar filters.** Month, visitor type, day type, traffic source, region, a page-value toggle and a switch to exclude the flagged anomaly sessions. Every chart and KPI responds to these filters.
# 3. **KPI row.** Five headline metrics, each with its difference from the unfiltered baseline, so the user sees immediately whether the selected segment is better or worse than average.
# 4. **Four dashboard tabs** that mirror the four Python dashboards, rebuilt with Plotly for interactivity (hover, zoom, legend toggling). Each tab has a short "how to read" caption and an automatically generated insight sentence.
# 5. **Data tab** with the filtered table, summary statistics and a download button.
# 6. **About tab** with the data source, citation and method notes.

# In[49]:


get_ipython().run_cell_magic('writefile', 'app.py', '# =============================================================================\n# Online Shoppers Purchasing Intention | Interactive Conversion Dashboard\n# Written from the Task 1 notebook (student 20350477). Run with: streamlit run app.py\n# =============================================================================\nimport numpy as np\nimport pandas as pd\nimport plotly.express as px\nimport plotly.graph_objects as go\nimport streamlit as st\nfrom pathlib import Path\n\nst.set_page_config(page_title="Online Shoppers Conversion Dashboard", page_icon="🛒", layout="wide")\n\n# ---------------------------------------------------------------------------\n# Constants: one colour meaning across the whole app (same as the notebook)\n# ---------------------------------------------------------------------------\nNAVY, TEAL, AMBER, GREY, RED = "#1f3b57", "#2a9d8f", "#e9a23b", "#8d99ae", "#c44e52"\nOUTCOME_COLORS = {"No purchase": GREY, "Purchase": TEAL}\nMONTH_ORDER = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]\nVISITOR_ORDER = ["New", "Returning", "Other"]\nCLEAN_FILE = "online_shoppers_clean.csv"\n\n\n# ---------------------------------------------------------------------------\n# Data loading (cached so the CSV is read once per session)\n# ---------------------------------------------------------------------------\n@st.cache_data\ndef load_data(path=CLEAN_FILE):\n    data = pd.read_csv(path)\n    present = [m for m in MONTH_ORDER if m in set(data["month"])]\n    data["month"] = pd.Categorical(data["month"], categories=present, ordered=True)\n    data["visitor_type"] = pd.Categorical(data["visitor_type"], categories=VISITOR_ORDER)\n    data["revenue"] = data["revenue"].astype(str).str.lower().eq("true")\n    data["weekend"] = data["weekend"].astype(str).str.lower().eq("true")\n    data["outcome"] = np.where(data["revenue"], "Purchase", "No purchase")\n    data["day_type"] = np.where(data["weekend"], "Weekend", "Weekday")\n    return data\n\n\ndef conv_table(data, by):\n    g = data.groupby(by, observed=True)["revenue"].agg(sessions="size", purchases="sum").reset_index()\n    g["conversion_pct"] = g["purchases"] / g["sessions"] * 100\n    return g\n\n\ndef wilson_ci(k, n, z=1.96):\n    p = k / n\n    denom = 1 + z ** 2 / n\n    centre = (p + z ** 2 / (2 * n)) / denom\n    half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / denom\n    return (centre - half) * 100, (centre + half) * 100\n\n\nif not Path(CLEAN_FILE).exists():\n    st.error(f"\'{CLEAN_FILE}\' not found. Run Part A of the notebook first (Section 8 exports it).")\n    st.stop()\n\ndf = load_data()\nBASE_CONV = df["revenue"].mean() * 100\n\n# ---------------------------------------------------------------------------\n# Sidebar filters\n# ---------------------------------------------------------------------------\nst.sidebar.header("Filters")\nst.sidebar.caption("Every chart and KPI updates with these filters.")\nmonths = st.sidebar.multiselect("Month", list(df["month"].cat.categories), default=list(df["month"].cat.categories))\nvisitors = st.sidebar.multiselect("Visitor type", [v for v in VISITOR_ORDER if v in set(df["visitor_type"].astype(str))],\n                                  default=[v for v in VISITOR_ORDER if v in set(df["visitor_type"].astype(str))])\nday_types = st.sidebar.multiselect("Day type", ["Weekday", "Weekend"], default=["Weekday", "Weekend"])\ntraffic_all = sorted(df["traffic_type"].unique(), key=lambda s: (s == "Other", len(s), s))\ntraffic = st.sidebar.multiselect("Traffic source", traffic_all, default=traffic_all)\nregion_all = sorted(df["region"].unique(), key=lambda s: (len(s), s))\nregions = st.sidebar.multiselect("Region", region_all, default=region_all)\npv_only = st.sidebar.toggle("Only sessions that reached a valued page (page value > 0)", value=False)\ndrop_flags = st.sidebar.toggle("Exclude flagged anomaly sessions", value=False,\n                               help="Timing gaps, zero-page sessions and bounce > exit (see notebook Section 4.6).")\n\nmask = (df["month"].isin(months) & df["visitor_type"].isin(visitors) & df["day_type"].isin(day_types)\n        & df["traffic_type"].isin(traffic) & df["region"].isin(regions))\nif pv_only:\n    mask &= df["page_value"] > 0\nif drop_flags:\n    mask &= df[["timing_gap_flag", "no_pageview_flag", "bounce_gt_exit_flag"]].sum(axis=1) == 0\nfdf = df[mask].copy()\n\nst.sidebar.markdown("---")\nst.sidebar.metric("Sessions selected", f"{len(fdf):,}", f"{len(fdf) / len(df):.0%} of all")\n\n# ---------------------------------------------------------------------------\n# Header and KPI row\n# ---------------------------------------------------------------------------\nst.title("🛒 Online Shoppers Conversion Dashboard")\nst.caption("Online Shoppers Purchasing Intention Dataset (Sakar & Kastro, 2018, UCI). "\n           "Clean data from the Task 1 notebook. Teal = purchase, grey = no purchase, red dashed = average.")\n\nif fdf.empty:\n    st.warning("No sessions match the current filters. Widen the selection in the sidebar.")\n    st.stop()\n\nconv_now = fdf["revenue"].mean() * 100\nk1, k2, k3, k4, k5 = st.columns(5)\nk1.metric("Sessions", f"{len(fdf):,}")\nk2.metric("Purchases", f"{int(fdf[\'revenue\'].sum()):,}")\nk3.metric("Conversion rate", f"{conv_now:.1f}%", f"{conv_now - BASE_CONV:+.1f} pts vs all")\nk4.metric("Median product pages", f"{fdf[\'product_pages\'].median():.0f}",\n          f"{fdf[\'product_pages\'].median() - df[\'product_pages\'].median():+.0f} vs all")\nk5.metric("Median exit rate", f"{fdf[\'exit_rate\'].median():.2%}",\n          f"{(fdf[\'exit_rate\'].median() - df[\'exit_rate\'].median()) * 100:+.2f} pts vs all", delta_color="inverse")\n\ntab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["1 · Overview", "2 · On-site behaviour", "3 · Timing & segments",\n                                              "4 · Conversion drivers", "Data", "About"])\n\n\ndef style(fig, height=380):\n    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10), legend_title_text="",\n                      font=dict(size=12), title_font=dict(size=15))\n    return fig\n\n\n# ---------------------------------------------------------------------------\n# Tab 1: Overview (Q1, Q2, Q3)\n# ---------------------------------------------------------------------------\nwith tab1:\n    st.caption("How often visitors buy, when they come and who they are.")\n    c1, c2 = st.columns([1, 2])\n    counts = fdf["outcome"].value_counts().reindex(["No purchase", "Purchase"]).fillna(0)\n    fig = go.Figure(go.Pie(labels=counts.index, values=counts.values, hole=0.55, sort=False,\n                           marker_colors=[GREY, TEAL], textinfo="percent+label"))\n    fig.add_annotation(text=f"<b>{conv_now:.1f}%</b><br>conversion", showarrow=False, font_size=16)\n    c1.plotly_chart(style(fig.update_layout(title="Q1 Purchase share", showlegend=False)), width="stretch")\n\n    m = conv_table(fdf, "month")\n    fig = go.Figure()\n    fig.add_bar(x=m["month"].astype(str), y=m["sessions"], name="Sessions", marker_color="#d9dee6", yaxis="y")\n    fig.add_scatter(x=m["month"].astype(str), y=m["conversion_pct"], name="Conversion %", yaxis="y2",\n                    mode="lines+markers+text", text=m["conversion_pct"].round(0).astype(int).astype(str) + "%",\n                    textposition="top center", line=dict(color=TEAL, width=3))\n    fig.update_layout(title="Q2 Sessions and conversion by month", yaxis=dict(title="Sessions"),\n                      yaxis2=dict(title="Conversion %", overlaying="y", side="right", showgrid=False,\n                                  range=[0, max(m["conversion_pct"].max() * 1.3, 1)]))\n    fig.add_hline(y=BASE_CONV, line_dash="dash", line_color=RED, yref="y2")\n    c2.plotly_chart(style(fig), width="stretch")\n\n    v = fdf.groupby(["visitor_type", "outcome"], observed=True).size().reset_index(name="sessions")\n    fig = px.bar(v, x="visitor_type", y="sessions", color="outcome", color_discrete_map=OUTCOME_COLORS,\n                 title="Q3 Sessions by visitor type and outcome", category_orders={"outcome": ["No purchase", "Purchase"]})\n    st.plotly_chart(style(fig), width="stretch")\n    best = m.loc[m["conversion_pct"].idxmax()]\n    st.info(f"**Insight:** in the current selection the best month is **{best[\'month\']}** "\n            f"({best[\'conversion_pct\']:.1f}% conversion on {int(best[\'sessions\']):,} sessions).")\n\n# ---------------------------------------------------------------------------\n# Tab 2: On-site behaviour (Q5, Q6, Q7, Q8)\n# ---------------------------------------------------------------------------\nwith tab2:\n    st.caption("How buyers behave differently from non-buyers during the session.")\n    c1, c2 = st.columns(2)\n    fig = px.violin(fdf, x="visitor_type", y="product_pages_capped", color="outcome", box=True,\n                    color_discrete_map=OUTCOME_COLORS, title="Q5 Product pages viewed (capped at 99th pct)",\n                    category_orders={"outcome": ["No purchase", "Purchase"]})\n    c1.plotly_chart(style(fig), width="stretch")\n    long = fdf.melt(id_vars="outcome", value_vars=["bounce_rate", "exit_rate"], var_name="metric", value_name="rate")\n    fig = px.box(long, x="metric", y="rate", color="outcome", color_discrete_map=OUTCOME_COLORS, points=False,\n                 title="Q6 Bounce and exit rates by outcome", category_orders={"outcome": ["No purchase", "Purchase"]})\n    c2.plotly_chart(style(fig.update_yaxes(tickformat=".0%")), width="stretch")\n    c3, c4 = st.columns(2)\n    fig = px.histogram(fdf.assign(minutes=fdf["product_duration_capped"] / 60), x="minutes", color="outcome",\n                       histnorm="probability density", nbins=60, barmode="overlay", opacity=0.6,\n                       color_discrete_map=OUTCOME_COLORS, title="Q7 Minutes on product pages (density)")\n    c3.plotly_chart(style(fig), width="stretch")\n    sample = fdf.sample(min(len(fdf), 4000), random_state=42)\n    fig = px.scatter(sample, x="bounce_rate", y="exit_rate", color="outcome", opacity=0.5,\n                     color_discrete_map=OUTCOME_COLORS, title="Q8 Bounce vs exit rate (sample of up to 4,000)")\n    fig.add_shape(type="line", x0=0, y0=0, x1=0.2, y1=0.2, line=dict(dash="dash", color=NAVY))\n    c4.plotly_chart(style(fig), width="stretch")\n    med = fdf.groupby("outcome")["product_duration"].median() / 60\n    if {"Purchase", "No purchase"} <= set(med.index):\n        st.info(f"**Insight:** buyers spend a median of **{med[\'Purchase\']:.1f} min** on product pages, "\n                f"against **{med[\'No purchase\']:.1f} min** for non-buyers.")\n\n# ---------------------------------------------------------------------------\n# Tab 3: Timing and segments (Q4, Q10, Q11, Q15)\n# ---------------------------------------------------------------------------\nwith tab3:\n    st.caption("When buyers come and which audiences convert. Small groups are less certain.")\n    g = fdf.groupby(["visitor_type", "month"], observed=True)["revenue"].agg(["mean", "size"]).reset_index()\n    g["conversion_pct"] = np.where(g["size"] >= 30, g["mean"] * 100, np.nan)\n    heat = g.pivot(index="visitor_type", columns="month", values="conversion_pct")\n    fig = px.imshow(heat, text_auto=".0f", color_continuous_scale="YlGnBu", aspect="auto",\n                    title="Q4 Conversion % by visitor type and month (blank: fewer than 30 sessions)")\n    st.plotly_chart(style(fig, 300), width="stretch")\n    c1, c2 = st.columns(2)\n    t = conv_table(fdf, "traffic_type").sort_values("conversion_pct")\n    fig = px.scatter(t, x="conversion_pct", y="traffic_type", size="sessions", color="conversion_pct",\n                     color_continuous_scale=[[0, GREY], [1, TEAL]], title="Q10 Conversion % by traffic source (size = sessions)")\n    fig.add_vline(x=BASE_CONV, line_dash="dash", line_color=RED)\n    c1.plotly_chart(style(fig, 420), width="stretch")\n    s = conv_table(fdf, "special_day")\n    s["low"], s["high"] = wilson_ci(s["purchases"], s["sessions"])\n    fig = go.Figure(go.Scatter(x=s["special_day"].astype(str), y=s["conversion_pct"], mode="lines+markers",\n                               line=dict(color=NAVY), error_y=dict(type="data", symmetric=False,\n                               array=s["high"] - s["conversion_pct"], arrayminus=s["conversion_pct"] - s["low"])))\n    fig.add_hline(y=BASE_CONV, line_dash="dash", line_color=RED)\n    fig.update_layout(title="Q11 Conversion % by closeness to a special day (95% CI)", xaxis_title="special_day")\n    c2.plotly_chart(style(fig, 420), width="stretch")\n    r = conv_table(fdf, "region")\n    r["low"], r["high"] = wilson_ci(r["purchases"], r["sessions"])\n    r = r.sort_values("region", key=lambda s: s.str.len() * 100 + s.str[-1:].map(ord))\n    fig = go.Figure(go.Scatter(x=r["region"], y=r["conversion_pct"], mode="markers", marker=dict(size=10, color=NAVY),\n                               error_y=dict(type="data", symmetric=False, array=r["high"] - r["conversion_pct"],\n                                            arrayminus=r["conversion_pct"] - r["low"])))\n    fig.add_hline(y=BASE_CONV, line_dash="dash", line_color=RED)\n    fig.update_layout(title="Q15 Conversion % by region with Wilson 95% intervals")\n    st.plotly_chart(style(fig), width="stretch")\n\n# ---------------------------------------------------------------------------\n# Tab 4: Conversion drivers (Q9, Q12, Q13, Q14)\n# ---------------------------------------------------------------------------\nwith tab4:\n    st.caption("What drives purchase and where visitors drop out.")\n    c1, c2 = st.columns(2)\n    bands = pd.cut(fdf["page_value"], [-0.001, 0, 10, 25, 50, 100, np.inf],\n                   labels=["0", "0-10", "10-25", "25-50", "50-100", ">100"])\n    b = conv_table(fdf.assign(pv_band=bands), "pv_band")\n    fig = px.bar(b, x="pv_band", y="conversion_pct", text=b["conversion_pct"].round(0).astype(int).astype(str) + "%",\n                 hover_data=["sessions"], color_discrete_sequence=[TEAL], title="Q12 Conversion % by page value band")\n    fig.add_hline(y=BASE_CONV, line_dash="dash", line_color=RED)\n    c1.plotly_chart(style(fig), width="stretch")\n    keep = pd.Series(True, index=fdf.index)\n    stages = []\n    for name, cond in [("All sessions", keep), ("Browsed products", fdf["product_pages"] >= 1),\n                       ("Engaged (>=10 product pages)", fdf["product_pages"] >= 10),\n                       ("Reached valued page", fdf["page_value"] > 0), ("Purchased", fdf["revenue"])]:\n        keep = keep & cond\n        stages.append((name, int(keep.sum())))\n    fig = go.Figure(go.Funnel(y=[s[0] for s in stages], x=[s[1] for s in stages], textinfo="value+percent initial",\n                              marker=dict(color=[NAVY, "#2f5d7c", "#3b7f8f", TEAL, AMBER])))\n    c2.plotly_chart(style(fig.update_layout(title="Q13 Purchase-path funnel")), width="stretch")\n    cols = ["admin_pages", "info_pages", "product_pages", "product_duration", "avg_time_per_page", "product_focus",\n            "bounce_rate", "exit_rate", "page_value", "special_day"]\n    corr = fdf[cols].assign(revenue=fdf["revenue"].astype(int)).corr(method="spearman")\n    fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,\n                    title="Q9 Spearman correlation (hover for values)")\n    st.plotly_chart(style(fig, 520), width="stretch")\n    rho = corr["revenue"].drop("revenue").sort_values(ascending=False)\n    st.info(f"**Insight:** the feature most strongly related to purchase in this selection is "\n            f"**{rho.index[0]}** (Spearman rho = {rho.iloc[0]:.2f}).")\n\n# ---------------------------------------------------------------------------\n# Tab 5: Data and download\n# ---------------------------------------------------------------------------\nwith tab5:\n    st.subheader("Filtered data")\n    show_cols = ["month", "visitor_type", "day_type", "traffic_type", "region", "product_pages", "product_duration",\n                 "bounce_rate", "exit_rate", "page_value", "special_day", "outcome"]\n    st.dataframe(fdf[show_cols].head(1000), width="stretch", height=380)\n    st.caption(f"Showing the first {min(1000, len(fdf)):,} of {len(fdf):,} selected sessions.")\n    st.subheader("Summary statistics")\n    st.dataframe(fdf[["product_pages", "product_duration", "bounce_rate", "exit_rate", "page_value"]].describe().T.round(3),\n                 width="stretch")\n    st.download_button("Download filtered data (CSV)", fdf.to_csv(index=False).encode("utf-8"),\n                       file_name="filtered_online_shoppers.csv", mime="text/csv")\n\n# ---------------------------------------------------------------------------\n# Tab 6: About\n# ---------------------------------------------------------------------------\nwith tab6:\n    st.markdown(\n        "**Data source.** Sakar, C. & Kastro, Y. (2018). *Online Shoppers Purchasing Intention Dataset* [Dataset]. "\n        "UCI Machine Learning Repository. https://doi.org/10.24432/C5F88Q\\n\\n"\n        "**Cleaning.** 125 exact duplicates removed; codes converted to categories (levels under 1% grouped as "\n        "\'Other\'); \'June\' standardised to \'Jun\'; skewed features capped at the 99th percentile in separate columns; "\n        "logical anomalies flagged, not deleted. Full details are in the Task 1 notebook.\\n\\n"\n        "**Reading the charts.** Teal = purchase, grey = no purchase, red dashed line = overall conversion of the "\n        "full clean dataset. Error bars are 95% Wilson confidence intervals.")\n')


# ### 14.2 Automated test of the app
# 
# **Purpose.** Before launching, the app is tested **headlessly** (without a browser) using Streamlit's official testing framework, `streamlit.testing.v1.AppTest`. This proves the app runs from top to bottom without errors, which is part of making the work reproducible.
# 
# **What the code does.**
# 
# 1. Runs `app.py` once with the default filters and reports any exception and the KPI values shown.
# 2. Changes the filters to a narrow segment (new visitors in November only) and runs the app again, checking that the KPIs update and no exception occurs.
# 3. Selects no months at all and checks that the app shows a friendly warning instead of crashing.

# In[50]:


import logging
from streamlit.testing.v1 import AppTest
for _name in list(logging.root.manager.loggerDict):        # hide harmless "bare mode" warnings
    if _name.startswith("streamlit"):
        logging.getLogger(_name).setLevel(logging.ERROR)

# Run 1: default filters
# AppTest resolves relative paths against its caller, so pass the absolute path
at = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=120).run()
print("Run 1 (all data)      | exceptions:", len(at.exception),
      "| KPIs:", {m.label: m.value for m in at.metric})

# Run 2: narrow segment -> new visitors in November
at.sidebar.multiselect[0].set_value(["Nov"])
at.sidebar.multiselect[1].set_value(["New"])
at.run()
print("Run 2 (New, Nov)      | exceptions:", len(at.exception),
      "| KPIs:", {m.label: m.value for m in at.metric})

# Run 3: empty selection -> the app should warn, not crash
at.sidebar.multiselect[0].set_value([])
at.run()
print("Run 3 (no month)      | exceptions:", len(at.exception),
      "| warning shown:", [w.value for w in at.warning])


# **Interpretation.** All three runs complete with **zero exceptions**. With all data selected the KPIs match the notebook (12,205 sessions, 15.6% conversion). Restricting the filters to new visitors in November raises the conversion rate well above the baseline, exactly as Q4 predicted, which confirms the filters work. An empty selection produces a clear warning message instead of an error.
# 
# ### 14.3 Launch the app
# 
# **Purpose.** Start the Streamlit server and open the app in the browser.
# 
# **What the code does.**
# 
# * **In Google Colab:** starts Streamlit in the background on port 8501 and uses Colab's built-in port proxy (`serve_kernel_port_as_window`) to open the app in a new browser tab. No extra account or token is needed. Optionally, setting `PUBLIC_LINK = True` also creates a temporary public link through Cloudflare's free quick tunnel, which is useful for recording the dashboard video on another device.
# * **Outside Colab:** the cell prints the one-line terminal command to run the app locally.
# 
# The server keeps running in the background; re-running the cell restarts it cleanly.

# In[51]:


import subprocess, time, os, re, urllib.request

PORT = 8501
PUBLIC_LINK = False        # set to True to also create a temporary public URL (Cloudflare quick tunnel)

def start_streamlit(port=PORT):
    # Stop any earlier instance, then start Streamlit in the background
    subprocess.run(["pkill", "-f", "streamlit run app.py"], capture_output=True)
    log = open("streamlit_log.txt", "w")
    proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py",
                             "--server.port", str(port), "--server.headless", "true",
                             "--server.enableCORS", "false", "--server.enableXsrfProtection", "false"],
                            stdout=log, stderr=subprocess.STDOUT)
    time.sleep(6)                                   # give the server a few seconds to start
    return proc

def public_tunnel(port=PORT, timeout=60):
    # Optional: temporary public link via a Cloudflare quick tunnel (no account needed)
    if not Path("cloudflared").exists():
        urllib.request.urlretrieve(
            "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64", "cloudflared")
        os.chmod("cloudflared", 0o755)
    tun = subprocess.Popen(["./cloudflared", "tunnel", "--url", f"http://localhost:{port}", "--no-autoupdate"],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    start = time.time()
    while time.time() - start < timeout:
        m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", tun.stdout.readline())
        if m:
            return m.group(0)
    return None

if IN_COLAB:
    server = start_streamlit()
    from google.colab import output
    output.serve_kernel_port_as_window(PORT, anchor_text="Click here to open the Streamlit dashboard")
    if PUBLIC_LINK:
        print("Public link (valid while this Colab session runs):", public_tunnel())
else:
    print("Not running in Colab. To launch the app locally, open a terminal in this folder and run:\n")
    print("    streamlit run app.py\n")
    print("then open http://localhost:8501 in a browser.")


# ## 15. Streamlit user documentation
# 
# ### 15.1 Purpose of the application
# 
# The app lets a non-technical user explore the conversion analysis interactively: choose a segment in the sidebar and every KPI and chart updates instantly. It reuses the clean data and the same fifteen analytical questions as the notebook, so its numbers always agree with the static dashboards.
# 
# ### 15.2 How to run it
# 
# | Environment | Steps |
# |---|---|
# | **Google Colab** | Run all cells. In Section 14.3 click *"Click here to open the Streamlit dashboard"*. For a link that works on another device, set `PUBLIC_LINK = True` and re-run the cell. |
# | **Local computer** | Run the notebook once (it creates `online_shoppers_clean.csv` and `app.py`), then in a terminal in the same folder run `streamlit run app.py` and open http://localhost:8501. |
# | **Requirements** | Python 3.9+, `streamlit`, `plotly`, `pandas`, `numpy` (installed in Section 1.1). |
# 
# ### 15.3 Sidebar filters
# 
# | Filter | Type | Effect |
# |---|---|---|
# | Month | multi-select | Restricts the data to the chosen months |
# | Visitor type | multi-select | New, Returning, Other |
# | Day type | multi-select | Weekday and/or weekend sessions |
# | Traffic source | multi-select | Grouped traffic-type codes (rare codes grouped as *Other*) |
# | Region | multi-select | Regions 1 to 9 |
# | Only sessions that reached a valued page | toggle | Keeps sessions with page value > 0 (late-funnel analysis) |
# | Exclude flagged anomaly sessions | toggle | Removes timing-gap, zero-page and bounce > exit sessions (sensitivity check) |
# 
# ### 15.4 KPIs
# 
# | KPI | Definition | Delta shown |
# |---|---|---|
# | Sessions | Number of sessions in the selection | n/a |
# | Purchases | Sessions with `revenue = True` | n/a |
# | Conversion rate | Purchases ÷ sessions | Percentage-point difference from all data |
# | Median product pages | Median of `product_pages` | Difference from all data |
# | Median exit rate | Median of `exit_rate` | Difference from all data (shown red if higher, because higher is worse) |
# 
# ### 15.5 Tabs
# 
# | Tab | Charts | Matches |
# |---|---|---|
# | 1 · Overview | Purchase donut, monthly sessions and conversion, visitor type by outcome | Dashboard 1 (Q1 to Q3) |
# | 2 · On-site behaviour | Product-page violins, bounce and exit boxes, product-time density, bounce vs exit scatter | Dashboard 2 (Q5 to Q8) |
# | 3 · Timing & segments | Visitor × month heatmap, traffic-source bubbles, special-day CI plot, region CI plot | Dashboard 3 (Q4, Q10, Q11, Q15) |
# | 4 · Conversion drivers | Page-value bands, funnel, Spearman heatmap | Dashboard 4 (Q9, Q12, Q13) |
# | Data | Filtered table (first 1,000 rows), summary statistics, CSV download | n/a |
# | About | Source, citation, cleaning summary, chart legend | n/a |
# 
# All Plotly charts support hover tooltips, zoom (drag), reset (double-click) and hiding a series by clicking its legend entry.
# 
# ### 15.6 Example use
# 
# *"Do new visitors in the autumn convert even better?"* Select Sep, Oct and Nov under **Month** and **New** under **Visitor type**. The conversion KPI rises well above the baseline and its green delta shows the gain in percentage points. Tab 3's heatmap shows which of the three months contributes most.
# 
# ### 15.7 Troubleshooting
# 
# | Problem | Fix |
# |---|---|
# | *"online_shoppers_clean.csv not found"* | Run Part A first; Section 8 creates the file. |
# | Link opens a blank page in Colab | Wait a few seconds and refresh; check `streamlit_log.txt` for errors. |
# | *"No sessions match the current filters"* | At least one filter is empty; re-select values in the sidebar. |
# | Public link does not appear | The tunnel download may be blocked on the network; use the Colab link instead. |

# # CLOSING
# 
# ## 16. Summary of findings, limitations and references
# 
# ### 16.1 Answers to the business questions
# 
# **BQ1: Which behaviours separate buyers from non-buyers?** Page value is the single strongest signal: three independent methods (Spearman correlation, page-value bands and mutual information) agree. Buyers also browse more product pages, spend about twice as long on them and have much lower exit and bounce rates. The biggest loss on the path to purchase happens before visitors reach a valued page.
# 
# **BQ2: How does conversion change over time?** Conversion is strongly seasonal: November is the most valuable month (high traffic and about 25% conversion), while May is busy but converts poorly and February barely converts. Sessions close to special days convert *below* average.
# 
# **BQ3: Do audiences convert differently?** New visitors convert at almost double the rate of returning visitors, and this holds month by month. Traffic source matters a great deal, with some sources converting far above average. Region does **not** matter: regional differences are within statistical noise.
# 
# **BQ4: Are the conclusions robust?** Yes. Keeping or removing duplicates, capping or not capping outliers, and keeping or removing flagged sessions changes the headline numbers by fractions of a percentage point and changes none of the conclusions.
# 
# ### 16.2 Recommendations
# 
# 1. **Guide visitors to high-value pages early** (featured products, related items, clear navigation), because reaching a valued page is the key step in the funnel.
# 2. **Concentrate conversion campaigns on the autumn**, especially October and November, and review why May's heavy traffic does not convert.
# 3. **Re-engage returning visitors** with saved baskets, reminders and personalised offers.
# 4. **Turn special-day browsing into sales** with gift guides, delivery-date guarantees and follow-up emails.
# 5. **Invest in the best-converting traffic sources** and review the quality of large, low-converting ones.
# 6. **Monitor exit rate by page** as an early-warning metric of leaks in the journey.
# 
# ### 16.3 Limitations
# 
# * The data cover **one year and only ten months** (January and April are missing), so seasonal conclusions cannot be checked across years.
# * Operating system, browser, region and traffic type are **anonymised codes**, so findings cannot be linked to named channels or places.
# * Each row is a **session, not a customer**; repeat purchasing behaviour cannot be studied.
# * `PageValues` is partly **defined by past transactions**, so its relationship with purchase is partly built in; it is a strong indicator but should be treated with care as a causal driver.
# * The analysis is **descriptive and correlational**; causal claims would need experiments (for example A/B tests).
# 
# ### 16.4 References
# 
# * Sakar, C. and Kastro, Y. (2018) *Online Shoppers Purchasing Intention Dataset* [Dataset]. UCI Machine Learning Repository. Available at: https://doi.org/10.24432/C5F88Q.
# * Sakar, C.O., Polat, S.O., Katircioglu, M. and Kastro, Y. (2019) 'Real-time prediction of online shoppers' purchasing intention using multilayer perceptron and LSTM recurrent neural networks', *Neural Computing and Applications*, 31(10), pp. 6893-6908.
# * Kraskov, A., Stögbauer, H. and Grassberger, P. (2004) 'Estimating mutual information', *Physical Review E*, 69(6), 066138.
# * Tukey, J.W. (1977) *Exploratory Data Analysis*. Reading, MA: Addison-Wesley.
# * Wilson, E.B. (1927) 'Probable inference, the law of succession, and statistical inference', *Journal of the American Statistical Association*, 22(158), pp. 209-212.
# * Pedregosa, F. et al. (2011) 'Scikit-learn: machine learning in Python', *Journal of Machine Learning Research*, 12, pp. 2825-2830.
# * Waskom, M.L. (2021) 'seaborn: statistical data visualization', *Journal of Open Source Software*, 6(60), 3021.
# * Streamlit (2024) *Streamlit documentation*. Available at: https://docs.streamlit.io.
