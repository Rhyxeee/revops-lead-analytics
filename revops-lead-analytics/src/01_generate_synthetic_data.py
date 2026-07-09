"""
01_generate_synthetic_data.py
------------------------------
Generates a SYNTHETIC real-estate lead file that mirrors the *structure and
statistical shape* of a real REISift-style export, with zero real records.

Distributions are calibrated to an aggregate profile only (county mix, value
quartiles, phone counts, etc.). Deliberate data-quality problems are injected so
the cleaning stage has something real to fix.

Output: data/synthetic_leads_raw.csv
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 2000
OUT = "data/synthetic_leads_raw.csv"

# ---- calibration targets (from the safe aggregate profile) ------------------
counties   = ["Hamilton", "Butler", "Warren", "Clermont", "Other"]
county_p   = [0.40, 0.29, 0.15, 0.11, 0.05]

# "list families" are the true source types; real exports bury these inside
# hundreds of campaign-coded list names, which is what cleaning must recover.
families   = ["Foreclosure", "Probate", "TaxDelinquent", "AbsenteeOwner", "HighEquity"]
family_p   = [0.22, 0.18, 0.20, 0.22, 0.18]

prop_types = ["Single Family", "Duplex", "Townhouse", "Multi Family", "Condo"]
prop_p     = [0.72, 0.10, 0.08, 0.06, 0.04]

# canonical funnel: New -> Contacted -> Follow Up -> Appointment Set ->
#                   Under Contract -> Sold  (plus terminal Not Interested / Dead)
def make_status(rng):
    """Return a canonical status by walking the funnel with realistic drop-off."""
    if rng.random() < 0.44:                # never meaningfully contacted
        return "New"
    if rng.random() < 0.28:                # contacted, no interest
        return rng.choice(["Not Interested", "Dead Lead"], p=[0.7, 0.3])
    if rng.random() < 0.45:
        return "Follow Up"
    if rng.random() < 0.45:
        return "Appointment Set"
    if rng.random() < 0.55:
        return "Under Contract"
    return "Sold"

# ---- build the clean underlying frame ---------------------------------------
county = rng.choice(counties, size=N, p=county_p)
family = rng.choice(families, size=N, p=family_p)

# dates across 18 months for time-series
start = pd.Timestamp("2025-01-01")
days  = rng.integers(0, 545, size=N)
date_added = start + pd.to_timedelta(days, unit="D")

# property attributes calibrated to medians/quartiles (lognormal-ish)
sqft   = np.clip(rng.normal(1550, 620, N), 480, 6000).round(0)
year   = np.clip(rng.normal(1957, 26, N), 1890, 2022).astype(int)
beds   = np.clip(rng.normal(2.9, 1.0, N), 1, 7).round(0)
baths  = np.clip(rng.normal(1.6, 0.7, N), 1, 5).round(0)
est_val = np.clip(rng.lognormal(mean=np.log(240000), sigma=0.45, size=N), 40000, 1500000).round(-2)
last_sale = np.clip(est_val * rng.uniform(0.25, 0.9, N), 10000, 1200000).round(-2)
equity = np.clip(rng.normal(72, 24, N), 0, 100).round(1)
taxes  = np.clip(est_val * rng.uniform(0.008, 0.02, N), 300, 30000).round(0)
ai_score = np.clip(rng.normal(70, 18, N), 1, 100).round(0)

phones = np.clip(rng.poisson(3.1, N), 0, 9)
connected = rng.random(N) < 0.58

status = np.array([make_status(rng) for _ in range(N)])

# assignment fee (revenue) only for Sold; realistic wholesale spread
assignment_fee = np.where(
    status == "Sold",
    np.clip(rng.normal(12500, 6000, N), 2500, 45000).round(-2),
    np.nan,
)

df = pd.DataFrame({
    "lead_id": [f"SYN-{i:05d}" for i in range(1, N + 1)],
    "date_added": date_added.strftime("%Y-%m-%d"),
    "county": county,
    "list_family_true": family,          # dropped before saving; for reference only
    "property_type": rng.choice(prop_types, size=N, p=prop_p),
    "year_built": year,
    "bedrooms": beds,
    "bathrooms": baths,
    "sqft": sqft,
    "estimated_value": est_val,
    "last_sale_price": last_sale,
    "equity_pct": equity,
    "total_taxes": taxes,
    "phones_on_file": phones,
    "phone_connected": connected,
    "investor_ai_score": ai_score,
    "status": status,
    "assignment_fee": assignment_fee,
})

# ============================================================================
# PHONE-LEVEL TABLE  (mirrors REISift "Phone Type/Status/Connected N" columns)
# One row per phone per lead. No real numbers — type/status/connection only.
# ============================================================================
PHONES_OUT = "data/synthetic_phones.csv"
type_choices = ["Mobile", "Landline", "VOIP"]
type_p       = [0.55, 0.30, 0.15]
# status probabilities conditional on phone type (Mobile is best quality)
status_by_type = {
    "Mobile":   (["Correct", "Wrong", "Unknown", "DNC"], [0.55, 0.15, 0.22, 0.08]),
    "Landline": (["Correct", "Wrong", "Unknown", "DNC"], [0.45, 0.20, 0.30, 0.05]),
    "VOIP":     (["Correct", "Wrong", "Unknown", "DNC"], [0.25, 0.35, 0.35, 0.05]),
}
# probability a dial connects (someone picks up), conditional on status
connect_by_status = {"Correct": 0.60, "Wrong": 0.20, "Unknown": 0.15, "DNC": 0.0}

phone_rows = []
for lid, k in zip(df["lead_id"], df["phones_on_file"]):
    for slot in range(1, int(k) + 1):
        ptype  = rng.choice(type_choices, p=type_p)
        labels, probs = status_by_type[ptype]
        pstat  = rng.choice(labels, p=probs)
        conn   = rng.random() < connect_by_status[pstat]
        phone_rows.append((lid, slot, ptype, pstat, bool(conn)))

phones = pd.DataFrame(phone_rows,
    columns=["lead_id", "phone_slot", "phone_type", "phone_status", "is_connected"])
phones.to_csv(PHONES_OUT, index=False)
print(f"Wrote {PHONES_OUT}: {len(phones)} phone records "
      f"({len(phones)/len(df):.1f} per lead)")

# ============================================================================
# INJECT REALISTIC MESS  (this is what the cleaning script will fix)
# ============================================================================

# 1) Messy, high-cardinality list names built from the true family + campaign code
def messy_list_name(fam, r):
    code = f"{r.integers(1,13):02d}{r.integers(2024,2027)}"
    variants = {
        "Foreclosure":  ["Foreclosure", "foreclosures", "FC", "Pre-Foreclosure"],
        "Probate":      ["Probate", "probate_list", "PROB", "Probate Leads"],
        "TaxDelinquent":["Tax Delinquent", "tax_delinq", "TAX-DEL", "Delinquent Taxes"],
        "AbsenteeOwner":["Absentee", "absentee_owner", "ABS", "Out of State Owner"],
        "HighEquity":   ["High Equity", "high_equity", "HIEQ", "Equity 60+"],
    }
    base = r.choice(variants[fam])
    sep  = r.choice([" - ", "_", " ", "-"])
    return f"{base}{sep}{code}"

df["list_name"] = [messy_list_name(f, rng) for f in df["list_family_true"]]
df = df.drop(columns=["list_family_true"])

# 2) Status: blank ~52%, and scramble spelling/casing/format of the rest
status_variants = {
    "New": ["", "", "new_lead", "New Lead", "NEW"],
    "Not Interested": ["not_interested", "not interested", "Not Interested", "NOT INTERESTED"],
    "Dead Lead": ["dead lead", "dead_lead", "Dead", "DEAD LEAD"],
    "Follow Up": ["follow_up", "Follow Up", "followup", "FU"],
    "Appointment Set": ["appointment set", "appt_set", "Appointment", "APPT SET"],
    "Under Contract": ["under contract", "under_contract", "push to podio", "UC"],
    "Sold": ["sold", "Sold", "SOLD", "closed"],
}
def scramble_status(s, r):
    opts = status_variants[s]
    return r.choice(opts)
df["status"] = [scramble_status(s, rng) for s in df["status"]]

# 3) Missingness in property attributes (~60% blank, matching ~37% populated)
for col in ["year_built", "bedrooms", "bathrooms", "sqft", "estimated_value",
            "last_sale_price", "equity_pct", "total_taxes", "investor_ai_score"]:
    mask = rng.random(N) < 0.60
    df.loc[mask, col] = np.nan

# 4) Numeric fields stored as dirty strings sometimes ($, commas, %)
def dirty_money(v, r):
    if pd.isna(v):
        return np.nan
    if r.random() < 0.5:
        return f"${v:,.0f}"
    return v
df["estimated_value"] = [dirty_money(v, rng) for v in df["estimated_value"]]
df["last_sale_price"] = [dirty_money(v, rng) for v in df["last_sale_price"]]
df["equity_pct"] = [f"{v:.0f}%" if (pd.notna(v) and rng.random() < 0.5) else v
                    for v in df["equity_pct"]]

# 5) County dirt: casing/whitespace + a few out-of-market strays + some blanks
def dirty_county(cty, r):
    if cty == "Other":
        return r.choice(["Montgomery", "Maricopa", "Sumter", "Franklin"])
    roll = r.random()
    if roll < 0.05: return ""                     # blank
    if roll < 0.12: return f" {cty.lower()} "     # whitespace + lowercase
    if roll < 0.18: return cty.upper()
    return cty
df["county"] = [dirty_county(c, rng) for c in df["county"]]

# 6) Duplicate rows (~3.5%) — exact dupes to be de-duplicated
dupe_idx = rng.choice(df.index, size=int(N * 0.035), replace=False)
df = pd.concat([df, df.loc[dupe_idx]], ignore_index=True)
df = df.sample(frac=1, random_state=1).reset_index(drop=True)  # shuffle

# reorder columns to look like an export
cols = ["lead_id", "date_added", "county", "list_name", "property_type",
        "year_built", "bedrooms", "bathrooms", "sqft", "estimated_value",
        "last_sale_price", "equity_pct", "total_taxes", "phones_on_file",
        "phone_connected", "investor_ai_score", "status", "assignment_fee"]
df = df[cols]

df.to_csv(OUT, index=False)
print(f"Wrote {OUT}: {df.shape[0]} rows x {df.shape[1]} cols "
      f"(includes injected duplicates & mess)")
print("Distinct list_name values:", df["list_name"].nunique())
print("Distinct raw status values:", df["status"].nunique())
