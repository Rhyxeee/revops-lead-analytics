"""
04_phone_quality.py
-------------------
Contact-data quality and dial prioritization on the synthetic phone table.
Answers: how good is our phone data, which phone types are worth dialing, and
which leads should callers hit first?

KPIs:
  - Correct Number Rate = % of phones with status 'Correct'
  - Connect (Pick-Up) Rate = % of dials that connect
  - DNC exposure = % flagged Do-Not-Call

In:  data/synthetic_phones.csv, data/synthetic_leads_clean.csv
Out: figures/phone_*.png, outputs/phone_kpi_summary.csv, outputs/dial_priority_tiers.csv
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "figure.dpi": 130, "font.size": 11, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
})
BLUE, AMBER, GREEN, PURPLE, RED = "#2563eb", "#f59e0b", "#16a34a", "#7c3aed", "#dc2626"

phones = pd.read_csv("data/synthetic_phones.csv")
leads  = pd.read_csv("data/synthetic_leads_clean.csv")[["lead_id", "county", "list_family"]]
df = phones.merge(leads, on="lead_id", how="left")

# ---- overall KPIs ----------------------------------------------------------
correct_rate = (df["phone_status"] == "Correct").mean() * 100
connect_rate = df["is_connected"].mean() * 100
dnc_rate     = (df["phone_status"] == "DNC").mean() * 100
print(f"Overall  | phones={len(df):,}  correct#={correct_rate:.1f}%  "
      f"connect={connect_rate:.1f}%  DNC={dnc_rate:.1f}%")

# ---- 1. quality by phone type ---------------------------------------------
by_type = df.groupby("phone_type").agg(
    phones=("lead_id", "size"),
    correct_rate=("phone_status", lambda s: (s == "Correct").mean() * 100),
    connect_rate=("is_connected", lambda s: s.mean() * 100),
).round(1).sort_values("connect_rate", ascending=False)
print("\nBy phone type:\n", by_type)

fig, ax = plt.subplots(figsize=(7.5, 4.3))
x = np.arange(len(by_type)); w = 0.38
ax.bar(x - w/2, by_type["correct_rate"], w, label="Correct number rate", color=BLUE)
ax.bar(x + w/2, by_type["connect_rate"], w, label="Connect (pick-up) rate", color=GREEN)
ax.set_xticks(x); ax.set_xticklabels(by_type.index)
ax.set_ylabel("%"); ax.set_title("Phone Data Quality by Type (synthetic)"); ax.legend()
for i, (c, k) in enumerate(zip(by_type["correct_rate"], by_type["connect_rate"])):
    ax.text(i - w/2, c + 1, f"{c:.0f}", ha="center", fontsize=9)
    ax.text(i + w/2, k + 1, f"{k:.0f}", ha="center", fontsize=9)
plt.tight_layout(); plt.savefig("figures/phone_quality_by_type.png"); plt.close()

# ---- 2. correct-number rate by lead source --------------------------------
by_src = df.groupby("list_family")["phone_status"].apply(
    lambda s: (s == "Correct").mean() * 100).round(1).sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(8.5, 4.3))
ax.bar(by_src.index, by_src.values, color=PURPLE)
ax.set_ylabel("Correct number rate %")
ax.set_title("Contact-Data Accuracy by Lead Source (synthetic)")
plt.xticks(rotation=25, ha="right")
for i, v in enumerate(by_src.values): ax.text(i, v + 0.4, f"{v:.0f}%", ha="center", fontsize=9)
plt.tight_layout(); plt.savefig("figures/phone_correct_by_source.png"); plt.close()

# ---- 3. dial-priority tiers per lead --------------------------------------
# Tier 1: has a Correct + Connected Mobile   -> call first
# Tier 2: has any Correct number             -> call next
# Tier 3: everything else                    -> low priority / re-skip
g = df.groupby("lead_id")
tier1 = g.apply(lambda x: (((x.phone_type == "Mobile") &
                            (x.phone_status == "Correct") &
                            (x.is_connected)).any()), include_groups=False)
anycorrect = g["phone_status"].apply(lambda s: (s == "Correct").any())
tiers = pd.DataFrame({"tier1": tier1, "anycorrect": anycorrect})
def to_tier(r):
    if r.tier1: return "Tier 1 — Call first"
    if r.anycorrect: return "Tier 2 — Call next"
    return "Tier 3 — Low priority"
tiers["dial_tier"] = tiers.apply(to_tier, axis=1)
tier_counts = tiers["dial_tier"].value_counts().reindex(
    ["Tier 1 — Call first", "Tier 2 — Call next", "Tier 3 — Low priority"])
print("\nDial-priority tiers:\n", tier_counts)

fig, ax = plt.subplots(figsize=(7.5, 4))
ax.bar(tier_counts.index, tier_counts.values, color=[GREEN, AMBER, RED])
ax.set_ylabel("Leads"); ax.set_title("Dial Priority Tiers (synthetic)")
for i, v in enumerate(tier_counts.values):
    ax.text(i, v + 8, f"{v:,}\n({v/len(tiers)*100:.0f}%)", ha="center", fontsize=9)
plt.xticks(rotation=10)
plt.tight_layout(); plt.savefig("figures/phone_dial_tiers.png"); plt.close()

# ---- exports ---------------------------------------------------------------
by_type.to_csv("outputs/phone_kpi_summary.csv")
tiers.reset_index().rename(columns={"index": "lead_id"})[["lead_id", "dial_tier"]] \
    .to_csv("outputs/dial_priority_tiers.csv", index=False)
print("\nSaved figures/phone_*.png, outputs/phone_kpi_summary.csv, "
      "outputs/dial_priority_tiers.csv")
