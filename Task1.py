#!/usr/bin/env python
# coding: utf-8
"""
Task 1 (student 20350477) - Online Shoppers Purchasing Intention.

How to run this file
--------------------
* Easiest:   streamlit run Task1.py
  Opens the interactive dashboard. On the first run the full analysis runs once in the
  background (about a minute) to create online_shoppers_clean.csv and app.py; later
  runs open the dashboard straight away.
* Full analysis + dashboard:   python Task1.py
  Runs every step (tables printed in the terminal, charts saved as PNG/PDF), then starts
  the dashboard at http://localhost:8501.
* Put online_shoppers_intention.csv in the same folder as this file if there is no internet.
"""

# =============================================================================
# Launcher: decides whether to run the analysis or show the dashboard
# =============================================================================
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
os.chdir(HERE)                                   # all input/output files live next to this script
APP_FILE, CLEAN_FILE_NAME = Path("app.py"), Path("online_shoppers_clean.csv")
IS_CHILD = os.environ.get("TASK1_CHILD") == "1"  # set when the launcher runs the analysis for Streamlit


def _running_under_streamlit():
    try:
        from streamlit.runtime import exists
        return exists()
    except Exception:
        return False


if _running_under_streamlit():
    # Started with "streamlit run Task1.py": show the dashboard, not the analysis script.
    import streamlit as st
    if not (APP_FILE.exists() and CLEAN_FILE_NAME.exists()):
        # First run: build the clean CSV and app.py by running the analysis once, without windows
        env = dict(os.environ, TASK1_CHILD="1", MPLBACKEND="Agg")
        result = subprocess.run([sys.executable, str(HERE / Path(__file__).name)],
                                env=env, capture_output=True, text=True)
        if result.returncode != 0 or not CLEAN_FILE_NAME.exists():
            st.error("The analysis step failed, so the dashboard data could not be created. "
                     "Check that online_shoppers_intention.csv is in the same folder as Task1.py.")
            st.code((result.stdout[-3000:] + "\n" + result.stderr[-3000:]).strip())
            st.stop()
    exec(compile(APP_FILE.read_text(encoding="utf-8"), str(HERE / APP_FILE), "exec"),
         {"__name__": "__main__", "__file__": str(HERE / APP_FILE)})
    st.stop()

# Plain "python Task1.py": draw charts off-screen so plt.show() never blocks the script
if "ipykernel" not in sys.modules and "google.colab" not in sys.modules:
    import matplotlib
    matplotlib.use("Agg")


# # DAS7000 Data Analytics and Visualisation: Task 1
# ## Online Shoppers Purchasing Intention: Pre-processing, Exploratory Analysis, Python Dashboards and Streamlit Application
#
# | Item | Detail |
# |---|---|
# | **Student number** | 20350477 |
# | **Module** | DAS7000 Data Analytics and Visualisation |
# | **Selected dataset** | **Online Shoppers Purchasing Intention Dataset** |
# | **Dataset link** | **https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset** |
# | **Dataset DOI** | https://doi.org/10.24432/C5F88Q |
# | **Citation** | Sakar, C. & Kastro, Y. (2018). *Online Shoppers Purchasing Intention Dataset* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5F88Q |
# | **Tools** | Python 3 (pandas, NumPy, matplotlib, seaborn, scikit-learn), Streamlit, Plotly |
# | **Environment** | Google Colab (also runs in any local Jupyter installation) |
#
# ---
#
# ### About this notebook
#
# This single notebook contains **every step of Task 1** in the order it was carried out, so that a reader can follow the whole analysis from the raw file to the finished dashboards without opening any other file:
#
# 1. **Part A: Data pre-processing.** The raw data are loaded, audited for quality problems (missing values, duplicates, inconsistent labels, coded categories, skew and outliers, logical anomalies) and cleaned. Every decision is justified and logged.
# 2. **Part B: Exploratory data analysis (EDA).** Fifteen analytical questions are defined and each one is answered with its own chart. Fifteen different chart types are used, chosen to suit the question rather than for decoration.
# 3. **Part C: Python dashboards.** The fifteen charts are combined into **four themed dashboards**, each telling one part of the business story. The dashboards are saved as PNG images and as one PDF.
# 4. **Part D: Robustness.** A sensitivity analysis checks whether the conclusions survive different processing choices, followed by a decision log and an executive challenge.
# 5. **Part E: Interactive Streamlit application.** The same analysis is packaged as an interactive web dashboard with filters. The application code is written and launched **from inside this notebook**, so no separate `.py` file needs to be submitted.
#
# ### How to reproduce the results
#
# * Open the notebook in Google Colab and choose **Runtime > Run all**.
# * The data load automatically: the notebook first looks for `online_shoppers_intention.csv` next to the notebook, then downloads it from the UCI repository with the `ucimlrepo` package, and finally (Colab only) asks for a manual upload.
# * A fixed random seed (`SEED = 42`) is used wherever randomness is involved (bootstrap intervals, simulated missing values), so every run produces identical numbers.
# * All output files (clean CSV, dashboard images and PDF, Streamlit app) are written to the working folder.


# ## Table of contents
#
# **Part A: Data pre-processing**
# * 0. Business context and analytical questions
# * 1. Environment set-up
# * 2. Load and inspect the raw data
# * 3. Data-quality audit
# * 4. Cleaning pipeline
# * 5. Scaling for modelling
# * 6. Pipeline reconciliation (audit trail)
# * 7. Missing-value robustness check
# * 8. Export of the clean dataset
#
# **Part B: Exploratory data analysis**
# * 9. Chart toolkit (shared style and helper functions)
# * 10. Fifteen questions, fifteen charts
#
# **Part C: Python dashboards**
# * 11. Four themed dashboards
#
# **Part D: Robustness and decisions**
# * 12. Sensitivity analysis
# * 13. Analytical decision log and executive challenge
#
# **Part E: Streamlit application**
# * 14. Writing, testing and launching the Streamlit app
# * 15. Streamlit user documentation
#
# **Closing**
# * 16. Summary of findings, limitations and references


# # PART A: DATA PRE-PROCESSING
#
# ## 0. Business context and analytical questions
#
# ### 0.1 The dataset
#
# The data describe **12,330 browsing sessions** on an e-commerce website, collected over one year. Each session belongs to a different user, which avoids the problem of one heavy user dominating the data. Each row records what the visitor did during the session (how many pages of each type they opened, how long they stayed, Google Analytics metrics such as bounce rate, exit rate and page value), some context (month, closeness to a special day, weekend, visitor type, technical codes for operating system, browser, region and traffic source) and, most importantly, whether the session ended in a purchase (`Revenue`).
#
# ### 0.2 Why this dataset fits the task
#
# The dataset has a clear business target, **online conversion**, which makes it easy to turn the analysis into actions a manager can take. It also contains a realistic mix of data types (counts, durations, ratios, ordered categories, nominal codes and Booleans), several genuine data-quality issues to resolve, and enough rows to support grouped comparisons.
#
# ### 0.3 Business questions
#
# Four high-level business questions (BQ) guide both the cleaning decisions and the analysis:
#
# | Code | Business question |
# |---|---|
# | **BQ1** | Which on-site behaviours (pages viewed, time on site, bounce and exit rates, page value) separate buying sessions from non-buying sessions? |
# | **BQ2** | How does conversion change over time: by month, season, weekend and closeness to a special day? |
# | **BQ3** | Do different audiences (new and returning visitors, traffic sources, regions) convert differently? |
# | **BQ4** | Do these conclusions survive other reasonable data-processing choices (sensitivity analysis)? |
#
# ### 0.4 Fifteen analytical questions (one chart each)
#
# To answer the business questions with evidence, each one is broken into specific analytical questions (Q1 to Q15). Each question is answered by one chart in Part B and every chart then appears in one of the four dashboards in Part C.
#
# | Q | Analytical question | Chart type | BQ | Dashboard |
# |---|---|---|---|---|
# | Q1 | What share of sessions end in a purchase? | Donut chart | BQ1 | D1 |
# | Q2 | How do traffic volume and conversion move across the months? | Combined bar and line (dual axis) | BQ2 | D1 |
# | Q3 | How are sessions split between visitor types and outcomes? | Stacked bar | BQ3 | D1 |
# | Q4 | Does the visitor-type effect hold in every month? | Annotated heatmap | BQ2, BQ3 | D3 |
# | Q5 | Do buyers browse more product pages, for every visitor type? | Split violin plot | BQ1 | D2 |
# | Q6 | Are bounce and exit rates lower in buying sessions? | Grouped box plot | BQ1 | D2 |
# | Q7 | Do buyers spend longer on product pages? | Kernel density (KDE) plot | BQ1 | D2 |
# | Q8 | How do bounce rate and exit rate relate to each other and to buying? | Scatter plot with hue | BQ1 | D2 |
# | Q9 | Which features move together, and which move with purchase? | Correlation heatmap (Spearman) | BQ1 | D4 |
# | Q10 | Which traffic sources convert best? | Lollipop chart | BQ3 | D3 |
# | Q11 | Does being close to a special day increase buying? | Point plot with 95% confidence intervals | BQ2 | D3 |
# | Q12 | How strongly does page value predict purchase? | Binned bar chart with volume labels | BQ1 | D4 |
# | Q13 | Where do sessions drop out on the path to purchase? | Funnel chart | BQ1 | D4 |
# | Q14 | Which features carry the most information about purchase? | Ranked mutual-information bar chart | BQ1 | D4 |
# | Q15 | Is conversion driven by one region? | Error-bar chart with Wilson 95% intervals | BQ3 | D3 |
#
# **Four dashboards:** D1 *Overview and audience*, D2 *On-site behaviour*, D3 *Timing and audience segments*, D4 *Conversion drivers*.


# ## 1. Environment set-up
#
# ### 1.1 Install the extra packages
#
# **Purpose.** Google Colab already includes pandas, NumPy, matplotlib, seaborn and scikit-learn. Three extra packages are needed:
#
# * `ucimlrepo` downloads the dataset directly from the UCI repository, so the notebook does not depend on a local copy of the file.
# * `streamlit` builds the interactive web application in Part E.
# * `plotly` draws the interactive charts used inside the Streamlit app.
#
# **What the code does.** The `%pip` magic installs the packages into the same Python environment the notebook is running in (`-q` keeps the output short). Re-running the cell is harmless: packages already present are skipped.


# Install the packages that are not pre-installed in Google Colab.
# %pip (rather than !pip) guarantees installation into the kernel's own environment.
# %pip install -q ucimlrepo streamlit plotly


# ### 1.2 Import libraries and fix global settings
#
# **Purpose.** All libraries are imported in one place so the dependencies of the notebook are visible at a glance.
#
# **What the code does.**
#
# 1. Imports the core data libraries (`pandas`, `numpy`), the plotting libraries (`matplotlib`, `seaborn`) and the scikit-learn tools used later for scaling, imputation and mutual information.
# 2. Sets `SEED = 42` and seeds NumPy, so that any random step gives the same result on every run (reproducibility).
# 3. Applies one consistent plotting theme and display options for tables.
# 4. Defines `md_table()`, a small helper that prints a DataFrame as a neat Markdown table. This is used for the audit summary and the decision log.
#
# **Why.** Fixing the seed and the style at the start means every later chart and number is reproducible and visually consistent.


# ---------------------------------------------------------------------------
# Core libraries
# ---------------------------------------------------------------------------
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.gridspec import GridSpec
from matplotlib.backends.backend_pdf import PdfPages
import seaborn as sns
try:
    from IPython.display import display, Markdown
except ImportError:          # plain Python without IPython
    display = print
    Markdown = str

# scikit-learn: scaling (Section 5), imputation experiment (Section 7), mutual information (Q14)
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.impute import SimpleImputer, KNNImputer
from sklearn.experimental import enable_iterative_imputer  # noqa: F401 (switches on IterativeImputer)
from sklearn.impute import IterativeImputer
from sklearn.feature_selection import mutual_info_classif

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

# ---------------------------------------------------------------------------
# Global settings
# ---------------------------------------------------------------------------
SEED = 42                                    # one fixed seed -> identical results on every run
np.random.seed(SEED)

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi": 110, "axes.titleweight": "bold", "axes.titlesize": 11})
pd.set_option("display.max_columns", 60)
pd.set_option("display.width", 170)
pd.set_option("display.float_format", lambda v: f"{v:,.3f}")

IN_COLAB = "google.colab" in sys.modules     # used to switch between Colab and local behaviour

def md_table(frame):
    # Turn a DataFrame into a Markdown table string (no extra dependency such as 'tabulate')
    head = "| " + " | ".join(str(c) for c in frame.columns) + " |"
    sep = "|" + "---|" * len(frame.columns)
    body = ["| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join([head, sep] + body)

print(f"pandas {pd.__version__} | numpy {np.__version__} | seaborn {sns.__version__} | running in Colab: {IN_COLAB}")


# ## 2. Load and inspect the raw data
#
# ### 2.1 Load the data
#
# **Purpose.** Read the raw dataset into a DataFrame called `df_raw`. This raw copy is **never modified**; every cleaning step works on copies, so the original values can always be re-checked and the sensitivity analysis (Section 12) can compare raw and clean results.
#
# **What the code does.** The loader tries three sources in order and stops at the first one that works:
#
# 1. **A local CSV file** called `online_shoppers_intention.csv`, in the notebook folder or in `/content` (Colab).
# 2. **The UCI repository**, using the official `ucimlrepo` code supplied with the dataset: `fetch_ucirepo(id=468)` returns the features `X` and the target `y`, which are joined back into one table. The dataset metadata are printed as a record of the source.
# 3. **Manual upload** (Colab only) if neither of the above is available.
#
# **Why.** A notebook that depends on one hard-coded file path breaks as soon as it is opened on another computer. The fallback chain keeps the notebook reproducible for the marker.


CSV_NAME = "online_shoppers_intention.csv"
CANDIDATE_PATHS = [Path(CSV_NAME), Path("/content") / CSV_NAME, Path("data") / CSV_NAME]

def load_data():
    # 1) A local copy of the CSV (fastest and works offline)
    for p in CANDIDATE_PATHS:
        if p.exists():
            print(f"Loaded local file: {p}")
            return pd.read_csv(p)

    # 2) The UCI Machine Learning Repository (official ucimlrepo snippet for dataset id 468)
    try:
        from ucimlrepo import fetch_ucirepo
        online_shoppers_purchasing_intention_dataset = fetch_ucirepo(id=468)
        X = online_shoppers_purchasing_intention_dataset.data.features      # 17 input variables
        y = online_shoppers_purchasing_intention_dataset.data.targets       # target: Revenue
        print("Loaded from UCI repository via ucimlrepo")
        print("Dataset name:", online_shoppers_purchasing_intention_dataset.metadata.get("name"))
        display(online_shoppers_purchasing_intention_dataset.variables)        # variable information
        frame = pd.concat([X, y], axis=1)
        frame.to_csv(CSV_NAME, index=False)                                     # cache a local copy
        return frame
    except Exception as err:                                                    # no internet or package
        print("UCI download not available:", err)

    # 3) Manual upload in Google Colab
    if IN_COLAB:
        from google.colab import files
        print(f"Please upload {CSV_NAME} ...")
        uploaded = files.upload()
        return pd.read_csv(next(iter(uploaded)))
    raise FileNotFoundError(f"Place {CSV_NAME} next to this notebook and run again.")

df_raw = load_data()

# Make sure the two Boolean columns really are Booleans, whichever source was used
for col in ["Weekend", "Revenue"]:
    if df_raw[col].dtype != bool:
        df_raw[col] = df_raw[col].astype(str).str.upper().map({"TRUE": True, "FALSE": False})

print(f"Raw data: {df_raw.shape[0]:,} rows x {df_raw.shape[1]} columns")
df_raw.head()


# **Interpretation.** The file loads as **12,330 rows and 18 columns**, matching the size published by UCI. The first rows already show the mix of data types: page counts and durations, small ratio values for bounce and exit rate, text for month and visitor type, small integers that are really category codes, and two True/False columns.
#
# ### 2.2 Structure of the data
#
# **Purpose.** Check the data type and the number of non-null values in each column. Wrong types (for example numbers stored as text) are a common source of silent errors.
#
# **What the code does.** `df_raw.info()` prints, for each column, its type and how many non-missing values it holds, plus the memory used.


# Data types and non-null counts for every column
df_raw.info()


# **Interpretation.** Every column has 12,330 non-null values, so there are **no explicit missing values**. Ten columns are numeric measurements, `Month` and `VisitorType` are text, and `Weekend` and `Revenue` are Boolean. Note that `OperatingSystems`, `Browser`, `Region` and `TrafficType` are stored as integers although they are **labels**, not quantities; this is fixed in Section 4.5.
#
# ### 2.3 Summary statistics
#
# **Purpose.** Look at the centre, spread and range of each numeric column to spot impossible values and heavy tails.
#
# **What the code does.** `describe()` returns count, mean, standard deviation, minimum, quartiles and maximum; `.T` transposes the table so each variable is one row and the table is easier to read.


# Summary statistics of the numeric columns (transposed: one row per variable)
df_raw.describe().T


# **Interpretation.** Two patterns stand out.
#
# * **No impossible values.** All minimums are zero or positive and both rate columns stay between 0 and 0.2.
# * **Very long right tails.** For most behaviour columns the maximum is many times the 75th percentile (for example `ProductRelated_Duration` has a 75th percentile of about 1,464 seconds but a maximum of about 63,974 seconds, roughly 18 hours). The median of `PageValues` is 0, meaning most sessions never reached a page linked to a transaction. These tails are investigated in Section 3.5 before deciding how to treat them.
#
# ### 2.4 Data dictionary
#
# The table explains what each original variable means, based on the documentation published with the dataset (Sakar et al., 2019).
#
# | Variable | Type | Meaning |
# |---|---|---|
# | `Administrative`, `Informational`, `ProductRelated` | count | Number of pages of each category visited in the session |
# | `Administrative_Duration`, `Informational_Duration`, `ProductRelated_Duration` | seconds | Total time spent on pages of each category |
# | `BounceRates` | ratio 0 to 1 | Average share of visits to the session's pages that left the site after that page only (Google Analytics) |
# | `ExitRates` | ratio 0 to 1 | Average share of page views that were the last in a session (Google Analytics) |
# | `PageValues` | numeric | Average value of the pages visited before a completed transaction (Google Analytics) |
# | `SpecialDay` | 0 to 1 | Closeness of the visit date to a special day such as Valentine's Day or Mother's Day |
# | `Month` | text | Month of the visit |
# | `OperatingSystems`, `Browser`, `Region`, `TrafficType` | integer **codes** | Anonymised category codes, not quantities |
# | `VisitorType` | text | New, returning or other visitor |
# | `Weekend` | Boolean | Visit took place at the weekend |
# | `Revenue` | Boolean | **Target:** the session ended in a purchase |


# ## 3. Data-quality audit
#
# Before changing anything, the raw data are tested for five kinds of problem: **missing values, duplicates, logical inconsistencies, categorical quality and outliers**. Each finding is recorded with its evidence and then turned into a cleaning decision in Section 4. Auditing first and cleaning second keeps the decisions evidence-based rather than automatic.
#
# ### 3.1 Missing values: explicit, disguised and structural
#
# **Purpose.** Missing data can hide in three ways, so three checks are run:
#
# 1. **Explicit** missing values (`NaN`) that pandas already recognises.
# 2. **Disguised** missing values: placeholder strings such as `"?"`, `"NA"` or `"null"` typed into text columns, which pandas reads as ordinary text.
# 3. **Structural zeros**: a zero can be a real value (the visitor opened no informational page) or a hidden gap (the value was not recorded). The share of zeros per column is plotted so this can be judged.
#
# **What the code does.** It counts `NaN` cells, searches the text columns for a list of common placeholders, and draws a horizontal bar chart of the percentage of zeros in each numeric column.


# (a) Explicit missing values (NaN) per column
missing_tbl = pd.DataFrame({"missing_count": df_raw.isna().sum(),
                            "missing_pct": df_raw.isna().mean() * 100})
print("Explicit missing cells in the whole dataset:", int(missing_tbl["missing_count"].sum()))

# (b) Disguised missing values: placeholder strings hiding in text / Boolean columns
placeholders = {"?", "na", "n/a", "null", "none", "nan", "-", ""}
text_cols = df_raw.select_dtypes(exclude="number").columns
disguised = {c: int(df_raw[c].astype(str).str.strip().str.lower().isin(placeholders).sum())
             for c in text_cols}
print("Placeholder strings found per text column:", disguised)

# (c) Zeros: real values or hidden gaps? Plot the share of zeros per numeric column
zero_share = (df_raw.select_dtypes("number") == 0).mean().mul(100).sort_values()
fig, ax = plt.subplots(figsize=(8, 4.8))
zero_share.plot.barh(ax=ax, color="#4C72B0")
ax.xaxis.set_major_formatter(mtick.PercentFormatter())
ax.set_xlabel("Share of sessions equal to 0")
ax.set_title("Share of zero values per numeric column")
plt.tight_layout(); plt.show()


# **Interpretation.** There are **no explicit nulls and no disguised placeholders**. Zeros are very common (around 78% of sessions have a page value of 0 and around 79% opened no informational page), but these are **genuine values**: a visitor who never opened an informational page really did view zero informational pages. Imputing them would invent behaviour that never happened. The only place where a zero might hide a gap is *duration = 0 while the page count is above 0*; that case is tested in Section 3.3.
#
# ### 3.2 Duplicate rows
#
# **Purpose.** Exact duplicate rows inflate counts and can bias rates. Before deleting them it is important to understand *what kind* of sessions they are.
#
# **What the code does.**
#
# 1. `duplicated(keep="first")` marks every row that is an exact copy of an earlier row (the first copy is kept).
# 2. A short profile of the duplicates is built: how many there are, what share of the data they represent, how many are purchases, how many recorded zero time on every page type, and how many have the maximum bounce rate of 0.2.


dup_mask = df_raw.duplicated(keep="first")          # True for the 2nd, 3rd, ... copy of a row
n_dup = int(dup_mask.sum())
dups = df_raw[dup_mask]

dup_profile = pd.Series({
    "Duplicate rows": n_dup,
    "Share of dataset (%)": round(n_dup / len(df_raw) * 100, 2),
    "Duplicates that are purchases": int(dups["Revenue"].sum()),
    "Duplicates with zero time on every page type": int((dups.filter(like="_Duration").sum(axis=1) == 0).sum()),
    "Duplicates with BounceRates = 0.2 (maximum)": int((dups["BounceRates"] == 0.2).sum()),
}, name="value")
dup_profile.to_frame()


# **Interpretation.** There are **125 exact duplicates (about 1% of the data)**. Almost all of them recorded **no time on any page and the maximum bounce rate of 0.2**, and none of them are purchases. This profile fits single-page "bounce" hits that the analytics tool logged more than once, not separate real visitors. Keeping them would slightly deflate the conversion rate, so they are removed in Section 4.2, and the effect of that decision is measured in the sensitivity analysis (Section 12).
#
# ### 3.3 Logical consistency rules
#
# **Purpose.** Values can be individually valid but impossible in combination. Eight business rules are tested.
#
# **What the code does.** Each rule is written as a Boolean condition; the number and share of rows that break it are collected into one table together with the planned action.
#
# | Rule | Why it matters |
# |---|---|
# | No negative counts or durations | Negative time or page counts are impossible |
# | Duration > 0 only if pages > 0 | Time cannot be spent on pages never opened |
# | Pages > 0 but duration = 0 | Analytics tools cannot time the last page of a visit, so this can be genuine |
# | Zero page views in all categories | Possible for very short sessions, but worth flagging |
# | Rates within [0, 1] | Bounce and exit rates are proportions |
# | Bounce rate > exit rate | Unusual, because every bounce is also an exit |
# | `SpecialDay` in {0, 0.2, ..., 1} | The variable is defined on these six steps only |
# | Category codes ≥ 1 | Codes start at 1 |


d = df_raw
dur_cols_raw = ["Administrative_Duration", "Informational_Duration", "ProductRelated_Duration"]
cnt_cols_raw = ["Administrative", "Informational", "ProductRelated"]
total_pages_raw = d[cnt_cols_raw].sum(axis=1)

# Pages were viewed but no time was recorded (the final page of a visit cannot be timed)
gap_raw = ((d.Administrative > 0) & (d.Administrative_Duration == 0)) | \
          ((d.Informational > 0) & (d.Informational_Duration == 0)) | \
          ((d.ProductRelated > 0) & (d.ProductRelated_Duration == 0))
# Time recorded although no page of that type was opened (would be impossible)
impossible_raw = ((d.Administrative == 0) & (d.Administrative_Duration > 0)) | \
                 ((d.Informational == 0) & (d.Informational_Duration > 0)) | \
                 ((d.ProductRelated == 0) & (d.ProductRelated_Duration > 0))

n_gap = int(gap_raw.sum())
n_zero_pages = int((total_pages_raw == 0).sum())
n_b_gt_e = int((d.BounceRates > d.ExitRates).sum())

rules = pd.DataFrame([
    ("Negative page counts or durations", int((d[cnt_cols_raw + dur_cols_raw] < 0).any(axis=1).sum()), "None needed"),
    ("Duration > 0 although page count = 0", int(impossible_raw.sum()), "None needed"),
    ("Page count > 0 but duration = 0 (time not recorded)", n_gap, "Keep; add timing_gap_flag"),
    ("Zero page views in all three categories", n_zero_pages, "Keep; add no_pageview_flag"),
    ("BounceRates or ExitRates outside [0, 1]",
     int(((d.BounceRates < 0) | (d.BounceRates > 1) | (d.ExitRates < 0) | (d.ExitRates > 1)).sum()), "None needed"),
    ("BounceRates > ExitRates (a bounce is also an exit)", n_b_gt_e, "Keep; add bounce_gt_exit_flag"),
    ("SpecialDay not in {0, 0.2, 0.4, 0.6, 0.8, 1}",
     int((~d.SpecialDay.isin([0, 0.2, 0.4, 0.6, 0.8, 1])).sum()), "None needed"),
    ("Category codes below 1",
     int((d[["OperatingSystems", "Browser", "Region", "TrafficType"]] < 1).any(axis=1).sum()), "None needed"),
], columns=["Rule tested", "Rows affected", "Action"])
rules["% of rows"] = (rules["Rows affected"] / len(d) * 100).round(2)
rules


# **Interpretation.** The data are **structurally sound**: no negative values, no impossible durations, every rate and `SpecialDay` value is in range, and every category code is valid. Three softer anomalies exist (timing gaps, sessions with no page views, and bounce rate above exit rate). They are plausible browsing behaviour rather than errors, so the rows are **kept and flagged** in Section 4.6. Flags allow later analysis to include or exclude these sessions without deleting data.
#
# ### 3.4 Categorical quality
#
# **Purpose.** Check the categorical columns for inconsistent spellings, missing levels, very rare levels and class imbalance in the target.
#
# **What the code does.**
#
# 1. Builds a table with the number of unique values, the share of the smallest category and how many categories cover less than 1% of sessions.
# 2. Prints the month labels found in the data.
# 3. Draws two charts: sessions per month (in calendar order) and the balance of the target variable.


cat_cols_raw = ["Month", "VisitorType", "OperatingSystems", "Browser", "Region", "TrafficType"]
cat_summary = pd.DataFrame({
    c: {"unique values": d[c].nunique(),
        "smallest category share (%)": round(d[c].value_counts(normalize=True).min() * 100, 2),
        "categories below 1% share": int((d[c].value_counts(normalize=True) < 0.01).sum())}
    for c in cat_cols_raw}).T
display(cat_summary)
print("Month labels found:", sorted(d.Month.unique()))

# Sessions per month (raw labels, calendar order) and balance of the target variable
order_raw = ["Feb", "Mar", "May", "June", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
d.Month.value_counts().reindex(order_raw).plot.bar(ax=axes[0], color="#4C72B0")
axes[0].set_title("Sessions per month (raw labels; Jan and Apr absent)")
axes[0].set_xlabel(""); axes[0].set_ylabel("Sessions")
d.Revenue.value_counts().rename({False: "No purchase", True: "Purchase"}).plot.bar(
    ax=axes[1], color=["#8C8C8C", "#55A868"])
axes[1].set_title("Target balance: Revenue"); axes[1].set_xlabel(""); axes[1].tick_params(axis="x", rotation=0)
plt.tight_layout(); plt.show()


# **Interpretation.**
#
# * **Inconsistent month label.** `Month` uses the full word *June* while every other month is a three-letter code. Left alone, *June* would sort in the wrong place and would not match a standard month list.
# * **Incomplete coverage.** Only 10 of 12 months are present (January and April are absent). This is a limitation of the data collection, not something that should be imputed.
# * **Coded categories.** `OperatingSystems`, `Browser`, `Region` and `TrafficType` are integer codes. Averaging them is meaningless, so they must become categories. Several codes cover under 1% of sessions; grouping them keeps charts and filters readable.
# * **Imbalanced target.** Only about **15% of sessions end in a purchase**. Conversion rates must therefore always be compared with this baseline, and any later model would need to account for the imbalance.
#
# ### 3.5 Outliers and skew
#
# **Purpose.** Decide whether extreme values are errors to delete or genuine behaviour to keep.
#
# **What the code does.**
#
# 1. For each behavioural feature it computes the Tukey upper fence (Q3 + 1.5 × IQR), the number of values above it, the skewness, the 99th percentile and the maximum.
# 2. It then compares the **purchase rate of the outlying sessions with the purchase rate of the rest**. This is the key test: if outliers buy more often, deleting them would remove the most valuable customers.
# 3. A grid of box plots shows the shape of each distribution.


cont_cols = ["Administrative", "Administrative_Duration", "Informational", "Informational_Duration",
             "ProductRelated", "ProductRelated_Duration", "BounceRates", "ExitRates", "PageValues"]
rows = []
for c in cont_cols:
    s = d[c]
    q1, q3 = s.quantile([0.25, 0.75])
    fence = q3 + 1.5 * (q3 - q1)                       # Tukey upper fence
    m = s > fence                                      # True = outlier by the IQR rule
    rows.append({"feature": c, "Q3": q3, "upper fence": fence, "outliers (n)": int(m.sum()),
                 "outliers (%)": m.mean() * 100, "skewness": s.skew(),
                 "99th pct": s.quantile(0.99), "max": s.max(),
                 "purchase rate, outliers (%)": d.loc[m, "Revenue"].mean() * 100 if m.any() else np.nan,
                 "purchase rate, others (%)": d.loc[~m, "Revenue"].mean() * 100})
outlier_tbl = pd.DataFrame(rows).set_index("feature")
display(outlier_tbl.round(2))

fig, axes = plt.subplots(3, 3, figsize=(13, 8.5))
for ax, c in zip(axes.ravel(), cont_cols):
    sns.boxplot(x=d[c], ax=ax, color="#8DA0CB", fliersize=2)
    ax.set_title(c); ax.set_xlabel("")
plt.suptitle("Distribution and outliers of the raw behavioural features", y=1.0, fontweight="bold")
plt.tight_layout(); plt.show()


# **Interpretation.**
#
# * Every behavioural feature is **strongly right-skewed**, with long tails in which the maximum is many times the 99th percentile.
# * The IQR rule is unreliable for zero-inflated columns such as `Informational` and `PageValues`: when Q1 and Q3 are both 0, *every* non-zero value is labelled an outlier. The **99th percentile** is therefore used as the capping point instead.
# * **Outliers are not errors.** For the page-count, duration and `PageValues` features, sessions in the tail **purchase far more often than the rest** (most strikingly for `PageValues`, where "outliers" buy more than half the time). Deleting them would remove the most valuable customers and bias conversion downwards. `BounceRates` and `ExitRates` behave the other way (high values mean the visitor left), but they are naturally bounded at 0.2 and need no capping.
#
# ### 3.6 Audit summary: issue, evidence, decision
#
# **Purpose.** Bring the audit together in one table that links every issue to its evidence and to the action taken in Section 4. This table is the bridge between the audit and the cleaning pipeline.


issues = pd.DataFrame([
    ("1. Duplicate sessions", f"{n_dup} exact duplicates ({n_dup/len(df_raw):.1%}), none are purchases",
     "Remove; keep raw copy for sensitivity analysis"),
    ("2. Missing values", "0 explicit, 0 disguised placeholders",
     "Nothing to impute; add a safety net and test imputers on a simulated copy"),
    ("3. Inconsistent labels", "'June' vs three-letter months; long visitor labels",
     "Standardise; make month an ordered category"),
    ("4. Coded categoricals", "4 columns store category codes as integers; some codes < 1% share",
     "Convert to categories; group rare codes as 'Other'"),
    ("5. Skew and outliers", f"skewness up to {outlier_tbl['skewness'].max():.1f}; tail sessions convert more",
     "Keep rows; add 99th-percentile capped and log columns"),
    ("6. Logical anomalies", f"{n_gap} timing gaps, {n_zero_pages} zero-page sessions, {n_b_gt_e} bounce > exit",
     "Keep; add flags"),
    ("7. Mixed scales", "counts 0-705, seconds 0-63,974, rates 0-0.2",
     "Standardised and normalised copies of the log features"),
    ("8. Limited coverage", "January and April absent; one-year window", "Document as a limitation"),
], columns=["Issue", "Evidence", "Decision"])
display(Markdown(md_table(issues)))


# ## 4. Cleaning pipeline
#
# ### 4.0 Design of the pipeline
#
# Each cleaning decision is written as a **small function that takes a DataFrame and returns a new one** (`step_rename`, `step_dedupe`, `step_missing`, and so on). This design has three advantages:
#
# * **Transparency**: each function does one thing and can be read on its own.
# * **Reproducibility**: the same functions can be re-applied to a new extract of the data.
# * **Traceability**: after every step `log_step()` records the number of rows, columns and missing cells. The resulting audit trail (Section 6) shows exactly what each decision did to the data.
#
# ### 4.1 Standardise column names
#
# **Purpose.** Replace the mixed-case original names with consistent, descriptive `snake_case` names (for example `ProductRelated_Duration` becomes `product_duration`). Short, consistent names are easier to type, read in charts and use as filter labels in the dashboards.
#
# **What the code does.** Defines a renaming dictionary, applies it in `step_rename()`, creates the audit-trail list and logs the first step.


RENAME_MAP = {
    "Administrative": "admin_pages", "Administrative_Duration": "admin_duration",
    "Informational": "info_pages", "Informational_Duration": "info_duration",
    "ProductRelated": "product_pages", "ProductRelated_Duration": "product_duration",
    "BounceRates": "bounce_rate", "ExitRates": "exit_rate", "PageValues": "page_value",
    "SpecialDay": "special_day", "Month": "month", "OperatingSystems": "os_code",
    "Browser": "browser_code", "Region": "region_code", "TrafficType": "traffic_type_code",
    "VisitorType": "visitor_type", "Weekend": "weekend", "Revenue": "revenue",
}

def step_rename(frame):
    # Return a copy with clean snake_case column names
    return frame.rename(columns=RENAME_MAP).copy()

audit_trail = []                                     # one entry per pipeline step
def log_step(name, frame):
    audit_trail.append({"Step": name, "Rows": len(frame), "Columns": frame.shape[1],
                        "Missing cells": int(frame.isna().sum().sum())})

df = step_rename(df_raw)
log_step("0. Raw data, columns renamed", df)
print(list(df.columns))


# ### 4.2 Remove exact duplicates
#
# **Purpose.** Remove the 125 duplicate bounce sessions identified in Section 3.2.
#
# **What the code does.** `drop_duplicates(keep="first")` keeps the first copy of each repeated row and deletes the others; `reset_index` renumbers the rows from 0. The row counts before and after are printed as a check.
#
# **Why.** The duplicates are logging artefacts (zero time, maximum bounce, no purchase) that would bias the conversion rate downwards. A raw copy is still available in `df_raw` for the sensitivity analysis.


def step_dedupe(frame):
    # Keep the first occurrence of every exact duplicate row
    return frame.drop_duplicates(keep="first").reset_index(drop=True)

before = len(df)
df = step_dedupe(df)
log_step("1. Remove exact duplicates", df)
print(f"Rows before: {before:,} | after: {len(df):,} | removed: {before - len(df):,}")


# **Interpretation.** 12,330 rows become **12,205 rows**; exactly the 125 duplicates were removed and nothing else changed.
#
# ### 4.3 Missing values: a safety net
#
# **Purpose.** The current file has no missing values, but a robust pipeline should still handle them if a future extract contains gaps.
#
# **What the code does.** For every column that contains missing values, numeric columns are filled with the **median** (which is not pulled by the long tails seen in Section 3.5) and categorical columns are filled with an explicit **"Unknown"** level (so missingness stays visible instead of being hidden inside a real category).
#
# **Why.** Section 7 tests this choice against more advanced imputers on simulated missing data, to show the safety net is a reasonable default.


def step_missing(frame):
    # Median for numeric columns, explicit 'Unknown' level for categorical / text columns
    out = frame.copy()
    for c in out.columns:
        if out[c].isna().any():
            if pd.api.types.is_numeric_dtype(out[c]):
                out[c] = out[c].fillna(out[c].median())
            else:
                if isinstance(out[c].dtype, pd.CategoricalDtype) and "Unknown" not in out[c].cat.categories:
                    out[c] = out[c].cat.add_categories("Unknown")
                out[c] = out[c].fillna("Unknown")
    return out

n_missing_before = int(df.isna().sum().sum())
df = step_missing(df)
log_step("2. Missing-value safety net (median / 'Unknown')", df)
print(f"Missing cells before: {n_missing_before} | after: {int(df.isna().sum().sum())}  (nothing needed imputing)")


# ### 4.4 Standardise labels and create ordered time variables
#
# **Purpose.** Fix the inconsistent month label and make time variables behave correctly in charts.
#
# **What the code does.**
#
# 1. Replaces `June` with `Jun` and checks (with `assert`) that every month label is now a valid three-letter code.
# 2. Converts `month` to an **ordered categorical** using only the months present in the data, so charts show calendar order instead of alphabetical order.
# 3. Adds `month_num` (1 to 12) and `quarter` (Q1 to Q4) for trend analysis.
# 4. Shortens the visitor labels (`Returning_Visitor` becomes `Returning`, `New_Visitor` becomes `New`) for cleaner chart axes.


MONTH_ORDER = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

def step_labels(frame):
    out = frame.copy()
    out["month"] = out["month"].astype(str).replace({"June": "Jun"})
    assert set(out["month"]) <= set(MONTH_ORDER), "Unexpected month label"
    present = [m for m in MONTH_ORDER if m in set(out["month"])]           # months that exist in the data
    out["month_num"] = out["month"].map({m: i + 1 for i, m in enumerate(MONTH_ORDER)}).astype(int)
    out["month"] = pd.Categorical(out["month"], categories=present, ordered=True)
    out["quarter"] = pd.Categorical("Q" + ((out["month_num"] - 1) // 3 + 1).astype(str),
                                    categories=["Q1", "Q2", "Q3", "Q4"], ordered=True)
    out["visitor_type"] = pd.Categorical(
        out["visitor_type"].astype(str).replace({"Returning_Visitor": "Returning", "New_Visitor": "New"}),
        categories=["New", "Returning", "Other"])
    return out

df = step_labels(df)
log_step("3. Standardise month / visitor labels", df)
display(df["month"].value_counts().sort_index().to_frame("sessions").T)
display(df["visitor_type"].value_counts().to_frame("sessions").T)


# **Interpretation.** The ten months now appear in calendar order (Feb to Dec) with `Jun` correctly placed. May, November, March and December carry most of the traffic. Returning visitors make up the large majority of sessions; new visitors form a much smaller group and "Other" is tiny.
#
# ### 4.5 Convert numeric codes to categories and group rare levels
#
# **Purpose.** `os_code`, `browser_code`, `region_code` and `traffic_type_code` are labels, so they are converted to categories with readable names (for example `Traffic 2`).
#
# **What the code does.**
#
# 1. `group_rare()` computes the share of each code. Codes with **at least 1% of sessions** keep their own label; the rest are merged into a single `Other` level.
# 2. `step_categoricals()` applies this to the four code columns, creates new named columns (`os`, `browser`, `region`, `traffic_type`) and drops the original integer columns.
# 3. The number of levels before and after grouping is printed.
#
# **Why.** Treating codes as numbers would let an analyst compute meaningless averages ("mean browser = 2.4"). Grouping very rare levels keeps dashboard filters short and avoids bars built on a handful of sessions, which would give unstable conversion rates.


CODE_COLS = {"os_code": ("os", "OS"), "browser_code": ("browser", "Browser"),
             "region_code": ("region", "Region"), "traffic_type_code": ("traffic_type", "Traffic")}

def group_rare(series, prefix, min_share=0.01):
    # Keep codes with >= min_share of sessions; merge the rest into 'Other'
    share = series.value_counts(normalize=True)
    keep = sorted(share[share >= min_share].index)
    labels = series.map(lambda v: f"{prefix} {v}" if v in keep else "Other")
    cats = [f"{prefix} {k}" for k in keep] + (["Other"] if (labels == "Other").any() else [])
    return pd.Categorical(labels, categories=cats)

def step_categoricals(frame):
    out = frame.copy()
    for old, (new, prefix) in CODE_COLS.items():
        out[new] = group_rare(out[old], prefix)
        out = out.drop(columns=old)
    return out

codes_before = {old: df[old].nunique() for old in CODE_COLS}
df = step_categoricals(df)
log_step("4. Codes -> categories, rare levels grouped", df)
print("Distinct levels before -> after grouping:",
      {old: f"{codes_before[old]} -> {df[new].nunique()}" for old, (new, _) in CODE_COLS.items()})
display(df["traffic_type"].value_counts().to_frame("sessions").T)


# **Interpretation.** The number of levels falls sharply for operating system, browser and traffic type, while all nine regions are large enough to keep. The traffic-type table shows a few dominant sources (Traffic 2, 1 and 3) and a long list of smaller ones, which is why grouping is useful.
#
# ### 4.6 Flag the logical anomalies (rows kept)
#
# **Purpose.** Mark the three soft anomalies found in Section 3.3 so they can be switched on or off in later analysis and in the Streamlit app.
#
# **What the code does.** Creates three 0/1 columns:
#
# * `timing_gap_flag`: pages were viewed but no time was recorded (the analytics tool cannot time the final page view).
# * `no_pageview_flag`: zero page views in all three categories.
# * `bounce_gt_exit_flag`: bounce rate above exit rate, unusual but still inside the valid range.
#
# A summary table shows how many sessions each flag affects and how often those sessions purchase.
#
# **Why flag rather than delete?** These sessions are plausible behaviour, and deleting them would quietly change the population being analysed. A flag keeps the evidence and lets the analyst test whether it matters.


def step_flags(frame):
    out = frame.copy()
    page_total = out[["admin_pages", "info_pages", "product_pages"]].sum(axis=1)
    out["timing_gap_flag"] = (
        ((out.admin_pages > 0) & (out.admin_duration == 0)) |
        ((out.info_pages > 0) & (out.info_duration == 0)) |
        ((out.product_pages > 0) & (out.product_duration == 0))
    ).astype(int)
    out["no_pageview_flag"] = (page_total == 0).astype(int)
    out["bounce_gt_exit_flag"] = (out.bounce_rate > out.exit_rate).astype(int)
    return out

df = step_flags(df)
log_step("5. Flag logical anomalies (rows kept)", df)

def flag_row(col):
    sel = df[col] == 1
    return {"sessions flagged": int(sel.sum()),
            "share of data (%)": round(sel.mean() * 100, 2),
            "purchase rate when flagged (%)": round(df.loc[sel, "revenue"].mean() * 100, 2) if sel.any() else 0.0}

flag_summary = pd.DataFrame({c: flag_row(c) for c in
                             ["timing_gap_flag", "no_pageview_flag", "bounce_gt_exit_flag"]}).T
display(flag_summary)


# **Interpretation.** The flagged groups are small and their purchase rates are below the overall rate of about 15.6%, which is consistent with short, low-engagement visits. Because they are kept and flagged, the Streamlit app (Part E) offers a switch to exclude them and check whether any conclusion changes.
#
# ### 4.7 Treat skew and outliers: cap, do not delete
#
# **Purpose.** Reduce the influence of extreme values on charts and models **without losing any rows**.
#
# **What the code does.** For each skewed behavioural feature two new partner columns are created and the original is left untouched:
#
# * `*_capped`: values above the **99th percentile** are set equal to the 99th percentile (winsorising), so a handful of extreme sessions no longer stretch chart axes.
# * `*_log`: `log1p` (the natural log of 1 + x) of the capped value, which pulls in the long tail and makes the feature suitable for density plots, correlation and scaling. `log1p` is used because it handles the many zeros safely (log1p(0) = 0).
#
# A table compares the skewness before and after, and two histograms show the effect on `product_duration`.
#
# **Why.** Section 3.5 showed that tail sessions buy more often, so deletion would bias the analysis. Capping plus log transformation keeps every customer while making the distributions readable.


SKEWED = ["admin_pages", "admin_duration", "info_pages", "info_duration",
          "product_pages", "product_duration", "page_value"]

def step_outliers(frame, cols=SKEWED, q=0.99):
    out = frame.copy()
    caps = {}
    for c in cols:
        cap = out[c].quantile(q)                     # 99th-percentile cap
        caps[c] = cap
        out[c + "_capped"] = out[c].clip(upper=cap)  # winsorised copy
        out[c + "_log"] = np.log1p(out[c + "_capped"])  # log1p handles zeros safely
    return out, caps

df, CAPS = step_outliers(df)
log_step("6. Cap at 99th pct + log transform (new columns)", df)

cap_tbl = pd.DataFrame({
    "99th-pct cap": pd.Series(CAPS),
    "raw max": df[SKEWED].max(),
    "sessions capped": {c: int((df[c] > CAPS[c]).sum()) for c in SKEWED},
    "skew raw": df[SKEWED].skew(),
    "skew after log": {c: df[c + "_log"].skew() for c in SKEWED},
}).round(2)
display(cap_tbl)

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
sns.histplot(df["product_duration"], bins=50, ax=axes[0], color="#4C72B0")
axes[0].set_title("product_duration (raw, right-skewed)"); axes[0].set_xlabel("seconds")
sns.histplot(df["product_duration_log"], bins=50, ax=axes[1], color="#55A868")
axes[1].set_title("product_duration_log (capped + log1p)"); axes[1].set_xlabel("log(1 + seconds)")
plt.tight_layout(); plt.show()


# **Interpretation.** Only about 1% of sessions (82 to 123 per feature) are capped, yet skewness drops dramatically: for example `admin_duration` falls from 5.6 to 0.2 and `product_pages` from 4.3 to almost 0. The zero-inflated `info_*` and `page_value` columns stay moderately skewed (about 1.8 to 1.9) because the large spike at zero cannot be removed by any transform, and `product_duration_log` becomes slightly left-skewed (-1.45) because of the sessions with zero recorded time. The histograms show the raw product-page time squeezed against the left edge, while the log version spreads it into a readable, roughly bell-shaped distribution.
#
# ### 4.8 Engineer business-friendly features
#
# **Purpose.** Create a few derived measures that answer the business questions more directly than the raw columns.
#
# **What the code does.**
#
# | New feature | Formula | Business meaning |
# |---|---|---|
# | `total_pages` | admin + info + product pages | Overall depth of the visit |
# | `total_duration` | sum of the three durations | Overall time on site (seconds) |
# | `avg_time_per_page` | total_duration / total_pages | How long the visitor dwells on a typical page |
# | `product_focus` | product_pages / total_pages | Share of the visit spent on products (a purchase-intent signal) |
# | `has_page_value` | 1 if page_value > 0 | The visitor reached a page linked to past transactions |
# | `special_day_flag` | 1 if special_day > 0 | The visit was in the run-up to a special day |
# | `outcome` | "Purchase" / "No purchase" | Readable label of the target for charts |
# | `day_type` | "Weekend" / "Weekday" | Readable label of `weekend` for charts |
#
# Division by zero is avoided with `np.where`: sessions with no pages receive 0.


def step_features(frame):
    out = frame.copy()
    out["total_pages"] = out[["admin_pages", "info_pages", "product_pages"]].sum(axis=1)
    out["total_duration"] = out[["admin_duration", "info_duration", "product_duration"]].sum(axis=1)
    out["avg_time_per_page"] = np.where(out["total_pages"] > 0,
                                        out["total_duration"] / out["total_pages"].clip(lower=1), 0.0)
    out["product_focus"] = np.where(out["total_pages"] > 0,
                                    out["product_pages"] / out["total_pages"].clip(lower=1), 0.0)
    out["has_page_value"] = (out["page_value"] > 0).astype(int)
    out["special_day_flag"] = (out["special_day"] > 0).astype(int)
    # Readable labels used on chart axes and legends
    out["outcome"] = pd.Categorical(np.where(out["revenue"], "Purchase", "No purchase"),
                                    categories=["No purchase", "Purchase"])
    out["day_type"] = pd.Categorical(np.where(out["weekend"], "Weekend", "Weekday"),
                                     categories=["Weekday", "Weekend"])
    return out

df = step_features(df)
log_step("7. Engineer derived features", df)
display(df[["total_pages", "total_duration", "avg_time_per_page",
            "product_focus", "has_page_value", "special_day_flag"]].describe().T.round(2))


# **Interpretation.** The median session views **20 pages** and lasts about **11.5 minutes** (691 seconds); the means (35 pages, 22 minutes) are much higher because of the long tail, which again shows why medians are used in the dashboards. On average about 90% of pages viewed are product pages, confirming that product browsing is the core activity on this site. Around 22% of sessions reached a page with a positive page value, and about 10% took place close to a special day.
#
# ## 5. Scaling for modelling
#
# **Purpose.** The features sit on very different scales (page counts up to a few hundred, seconds up to tens of thousands, rates up to 0.2). Many models and distance-based methods are sensitive to scale, so two scaled versions of the log features are produced.
#
# **What the code does.**
#
# * `df_standardised`: z-scores using `StandardScaler` (mean 0, standard deviation 1), suited to linear and distance-based models.
# * `df_normalised`: min-max scaling to the 0 to 1 range with `MinMaxScaler`, suited to neural networks and to comparing features on one axis.
#
# The checks print the mean and standard deviation (should be 0 and 1) and the minimum and maximum (should be 0 and 1).
#
# **Why separate frames?** The main `df` keeps the readable, business-friendly values that the dashboards use. Scaled values (for example "page value = 1.7 standard deviations") would confuse a business audience, so they live in their own frames.


LOG_FEATURES = [c + "_log" for c in SKEWED] + ["bounce_rate", "exit_rate"]

std_scaler = StandardScaler()
mm_scaler = MinMaxScaler()

df_standardised = df.copy()
df_standardised[LOG_FEATURES] = std_scaler.fit_transform(df[LOG_FEATURES])

df_normalised = df.copy()
df_normalised[LOG_FEATURES] = mm_scaler.fit_transform(df[LOG_FEATURES])

print("Standardised features (expected mean ~0, std ~1):")
display(df_standardised[LOG_FEATURES].agg(["mean", "std"]).T.round(3))
print("Normalised features (expected min 0, max 1):")
display(df_normalised[LOG_FEATURES].agg(["min", "max"]).T.round(3))


# **Interpretation.** Every standardised feature has a mean of 0 and a standard deviation of 1, and every normalised feature runs exactly from 0 to 1, so both transformations worked as intended.
#
# ## 6. Pipeline reconciliation (audit trail)
#
# **Purpose.** Show, in one table, what each cleaning step did to the shape of the data. This makes the cleaning fully transparent and lets a reader verify that no rows were lost by accident.
#
# **What the code does.** Converts the `audit_trail` list into a table and prints a short reconciliation of the start and end shapes.


trail = pd.DataFrame(audit_trail)
display(trail)

print(f"Start: {len(df_raw):,} rows x {df_raw.shape[1]} columns")
print(f"End:   {len(df):,} rows x {df.shape[1]} columns")
print(f"Rows removed (exact duplicates only): {len(df_raw) - len(df):,}")
print(f"Columns added (time, flags, capped, log, engineered, labels): {df.shape[1] - df_raw.shape[1]}")
print(f"Missing cells in the final clean dataset: {int(df.isna().sum().sum())}")


# **Interpretation.** The only step that removed rows was de-duplication (125 rows). Every other step either relabelled columns or **added** information (flags, capped and log copies, engineered features), and the final dataset has **no missing cells**. The audit trail confirms that the pipeline did exactly what the audit planned.
#
# ## 7. Missing-value robustness check (simulated)
#
# **Purpose.** The real data had no gaps, so nothing was imputed. To show that the median safety net in Section 4.3 is defensible, missing values are **simulated** and different imputation methods are compared against the known truth.
#
# **What the code does.**
#
# 1. Takes the seven skewed features as the "truth".
# 2. Blanks **10% of the cells at random** (fixed seed, so the same cells are blanked every run).
# 3. Refills the blanks with four imputers: median, mean, K-nearest neighbours (k = 5) and iterative imputation (MICE).
# 4. Scores each imputer by the **root mean squared error (RMSE)** and mean absolute error between the imputed and true values. Lower is better.
#
# **Why.** This is a sensitivity check on a processing assumption, not a change to the delivered data. It answers the question: "if gaps did appear, would the choice of imputer change the data much?"


rng = np.random.default_rng(SEED)
truth = df[SKEWED].copy()
mask = rng.random(truth.shape) < 0.10          # 10% of cells blanked at random
sim_missing = truth.mask(mask)
print(f"Cells blanked for the experiment: {int(mask.sum()):,} ({mask.mean() * 100:.1f}% of {truth.size:,})")

experiments = [
    ("Median (SimpleImputer)", SimpleImputer(strategy="median")),
    ("Mean (SimpleImputer)",   SimpleImputer(strategy="mean")),
    ("KNN (k=5)",              KNNImputer(n_neighbors=5)),
    ("Iterative / MICE",       IterativeImputer(random_state=SEED, max_iter=10)),
]
scores = []
for name, imputer in experiments:
    filled = imputer.fit_transform(sim_missing)
    err = (filled - truth.values)[mask]
    scores.append({"Imputer": name,
                   "RMSE vs truth": np.sqrt(np.mean(err ** 2)),
                   "Mean abs error": np.mean(np.abs(err))})
scores = pd.DataFrame(scores).set_index("Imputer").round(3)
display(scores)


# **Interpretation.** **Iterative imputation (MICE) is clearly the most accurate** (RMSE about 371 against 675 to 712 for the others, and the lowest mean absolute error of about 97), because it predicts each feature from the related ones (for example, page counts predict durations). KNN is only slightly better than the simple methods. The median and the mean trade places: the mean has a lower RMSE (it is less wrong on the rare large values) while the median has a lower mean absolute error (it is closer to the many small values).
#
# **Decision.** The median remains a sensible *safety net* for the current data, which have no gaps at all: it is transparent, fast and cannot invent extreme values. **If a future extract arrived with a meaningful share of missing values, MICE should replace it**, and this experiment provides the evidence for that upgrade.
#
# ## 8. Export of the clean dataset
#
# **Purpose.** Save the cleaned and enriched dataset so that the Streamlit app (Part E) and any later modelling use exactly the same data, without repeating the cleaning.
#
# **What the code does.** Writes `online_shoppers_clean.csv` and prints a manifest that groups the delivered columns by role.


CLEAN_FILE = "online_shoppers_clean.csv"
df.to_csv(CLEAN_FILE, index=False)
print(f"Saved {CLEAN_FILE}: {len(df):,} rows x {df.shape[1]} columns")

roles = {
    "Behaviour (raw)": ["admin_pages", "admin_duration", "info_pages", "info_duration",
                        "product_pages", "product_duration", "bounce_rate", "exit_rate", "page_value"],
    "Capped / log": [c for c in df.columns if c.endswith(("_capped", "_log"))],
    "Engineered": ["total_pages", "total_duration", "avg_time_per_page", "product_focus",
                   "has_page_value", "special_day_flag"],
    "Flags": ["timing_gap_flag", "no_pageview_flag", "bounce_gt_exit_flag"],
    "Categorical / time": ["month", "month_num", "quarter", "visitor_type", "weekend", "day_type",
                           "os", "browser", "region", "traffic_type", "special_day"],
    "Target": ["revenue", "outcome"],
}
display(Markdown(md_table(pd.DataFrame(
    [(role, len(cols), ", ".join(cols)) for role, cols in roles.items()],
    columns=["Column group", "Count", "Columns"]))))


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


# %%writefile app.py
Path("app.py").write_text(r'''# =============================================================================
# Online Shoppers Purchasing Intention | Interactive Conversion Dashboard
# Written from the Task 1 notebook (student 20350477). Run with: streamlit run app.py
# =============================================================================
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from pathlib import Path

st.set_page_config(page_title="Online Shoppers Conversion Dashboard", page_icon="🛒", layout="wide")

# ---------------------------------------------------------------------------
# Constants: one colour meaning across the whole app (same as the notebook)
# ---------------------------------------------------------------------------
NAVY, TEAL, AMBER, GREY, RED = "#1f3b57", "#2a9d8f", "#e9a23b", "#8d99ae", "#c44e52"
OUTCOME_COLORS = {"No purchase": GREY, "Purchase": TEAL}
MONTH_ORDER = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
VISITOR_ORDER = ["New", "Returning", "Other"]
CLEAN_FILE = "online_shoppers_clean.csv"


# ---------------------------------------------------------------------------
# Data loading (cached so the CSV is read once per session)
# ---------------------------------------------------------------------------
@st.cache_data
def load_data(path=CLEAN_FILE):
    data = pd.read_csv(path)
    present = [m for m in MONTH_ORDER if m in set(data["month"])]
    data["month"] = pd.Categorical(data["month"], categories=present, ordered=True)
    data["visitor_type"] = pd.Categorical(data["visitor_type"], categories=VISITOR_ORDER)
    data["revenue"] = data["revenue"].astype(str).str.lower().eq("true")
    data["weekend"] = data["weekend"].astype(str).str.lower().eq("true")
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


if not Path(CLEAN_FILE).exists():
    st.error(f"'{CLEAN_FILE}' not found. Run Part A of the notebook first (Section 8 exports it).")
    st.stop()

df = load_data()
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
        "full clean dataset. Error bars are 95% Wilson confidence intervals.")''', encoding="utf-8")
print("Wrote app.py")


# ### 14.2 Automated test of the app
#
# **Purpose.** Before launching, the app is tested **headlessly** (without a browser) using Streamlit's official testing framework, `streamlit.testing.v1.AppTest`. This proves the app runs from top to bottom without errors, which is part of making the work reproducible.
#
# **What the code does.**
#
# 1. Runs `app.py` once with the default filters and reports any exception and the KPI values shown.
# 2. Changes the filters to a narrow segment (new visitors in November only) and runs the app again, checking that the KPIs update and no exception occurs.
# 3. Selects no months at all and checks that the app shows a friendly warning instead of crashing.


if not IS_CHILD:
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
elif not IS_CHILD:
    print("Starting the dashboard at http://localhost:8501  (press Ctrl+C to stop)")
    subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", str(PORT)])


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



