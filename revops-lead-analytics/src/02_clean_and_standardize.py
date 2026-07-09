"""
02_clean_and_standardize.py
---------------------------
Takes the messy synthetic export and produces an analysis-ready file, logging
every fix so the repo shows a clear before/after data-quality story.

In:  data/synthetic_leads_raw.csv
Out: data/synthetic_leads_clean.csv
     outputs/cleaning_report.txt
"""
import re
import numpy as np
import pandas as pd

RAW   = "data/synthetic_leads_raw.csv"
CLEAN = "data/synthetic_leads_clean.csv"
REPORT = "outputs/cleaning_report.txt"

log_lines = []
def log(msg):
    print(msg)
    log_lines.append(msg)

df = pd.read_csv(RAW, dtype=str)         # read all as str; we parse deliberately
n0 = len(df)
log(f"Loaded raw: {n0} rows, {df.shape[1]} columns")

# ---- 1. De-duplicate exact rows on lead_id --------------------------------
dupes = df.duplicated(subset=["lead_id"]).sum()
df = df.drop_duplicates(subset=["lead_id"], keep="first").reset_index(drop=True)
log(f"[dedup] removed {dupes} duplicate lead_id rows -> {len(df)} unique leads")

# ---- 2. Standardize county -------------------------------------------------
in_market = {"hamilton": "Hamilton", "butler": "Butler",
             "warren": "Warren", "clermont": "Clermont"}
def fix_county(x):
    if pd.isna(x) or str(x).strip() == "":
        return "Unknown"
    key = str(x).strip().lower()
    if key in in_market:
        return in_market[key]
    return "Other (out of market)"
before_unknown = df["county"].isna().sum() + (df["county"].astype(str).str.strip() == "").sum()
df["county"] = df["county"].map(fix_county)
oom = (df["county"] == "Other (out of market)").sum()
log(f"[county] normalized casing/whitespace; {before_unknown} blank -> 'Unknown'; "
    f"{oom} out-of-market rows flagged")

# ---- 3. Standardize status into a canonical funnel vocabulary --------------
status_map = {
    "": "New", "new_lead": "New", "new lead": "New", "new": "New",
    "not_interested": "Not Interested", "not interested": "Not Interested",
    "dead": "Dead Lead", "dead lead": "Dead Lead", "dead_lead": "Dead Lead",
    "follow_up": "Follow Up", "follow up": "Follow Up", "followup": "Follow Up", "fu": "Follow Up",
    "appointment set": "Appointment Set", "appt_set": "Appointment Set",
    "appointment": "Appointment Set", "appt set": "Appointment Set",
    "under contract": "Under Contract", "under_contract": "Under Contract",
    "push to podio": "Under Contract", "uc": "Under Contract",
    "sold": "Sold", "closed": "Sold",
}
def fix_status(x):
    key = "" if pd.isna(x) else str(x).strip().lower()
    return status_map.get(key, "New")
raw_status_n = df["status"].nunique(dropna=False)
df["status"] = df["status"].map(fix_status)
log(f"[status] collapsed {raw_status_n} raw spellings -> "
    f"{df['status'].nunique()} canonical values: {sorted(df['status'].unique())}")

# ---- 4. Parse dirty numeric fields ----------------------------------------
def to_number(x):
    if pd.isna(x):
        return np.nan
    s = re.sub(r"[^0-9.\-]", "", str(x))   # strip $ , % spaces
    return float(s) if s not in ("", "-", ".") else np.nan

num_cols = ["year_built", "bedrooms", "bathrooms", "sqft", "estimated_value",
            "last_sale_price", "equity_pct", "total_taxes", "phones_on_file",
            "investor_ai_score", "assignment_fee"]
for c in num_cols:
    df[c] = df[c].map(to_number)
df["phone_connected"] = df["phone_connected"].map(
    lambda x: str(x).strip().lower() in ("true", "1", "yes"))
log(f"[numeric] parsed {len(num_cols)} fields from strings ($ , % stripped) to numbers")

# ---- 5. Recover list_family from messy list_name --------------------------
family_patterns = [
    ("Foreclosure",   r"forecl|^fc\b|pre-forecl"),
    ("Probate",       r"probat|^prob\b"),
    ("Tax Delinquent",r"tax|delinq"),
    ("Absentee Owner",r"absent|out of state|^abs\b"),
    ("High Equity",   r"equity|hieq|60\+"),
]
def to_family(name):
    s = str(name).lower()
    for fam, pat in family_patterns:
        if re.search(pat, s):
            return fam
    return "Other/Unmapped"
n_raw_lists = df["list_name"].nunique()
df["list_family"] = df["list_name"].map(to_family)
log(f"[list] mapped {n_raw_lists} distinct list names -> "
    f"{df['list_family'].nunique()} source families: {sorted(df['list_family'].unique())}")

# ---- 6. Derive funnel stage flags (cumulative) ----------------------------
order = {"New": 0, "Not Interested": 0, "Dead Lead": 0, "Follow Up": 1,
         "Appointment Set": 2, "Under Contract": 3, "Sold": 4}
df["stage_rank"] = df["status"].map(order)
df["reached_contact"]    = df["status"].isin(
    ["Follow Up", "Appointment Set", "Under Contract", "Sold", "Not Interested", "Dead Lead"])
df["reached_appointment"] = df["stage_rank"] >= 2
df["reached_contract"]    = df["stage_rank"] >= 3
df["converted"]           = df["status"] == "Sold"
log(f"[funnel] derived stage flags; conversion (Sold) = "
    f"{df['converted'].mean()*100:.1f}% of leads")

# ---- 7. Parse date + add month key ----------------------------------------
df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")
df["month"] = df["date_added"].dt.to_period("M").astype(str)

# ---- 8. Missingness report (kept, not imputed — documented instead) --------
miss = (df[num_cols].isna().mean() * 100).round(1).sort_values(ascending=False)
log("[missing] % missing after parse (left as-is, documented in dictionary):")
for c, v in miss.items():
    log(f"          {c:20s} {v:>5}%")

# ---- save ------------------------------------------------------------------
df.to_csv(CLEAN, index=False)
log(f"\nWrote {CLEAN}: {len(df)} rows x {df.shape[1]} cols")
with open(REPORT, "w") as f:
    f.write("\n".join(log_lines))
print(f"Wrote {REPORT}")
