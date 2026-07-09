"""
03_analysis_funnel_roi.py
-------------------------
RevOps analysis on the cleaned synthetic leads:
  - acquisition funnel + stage conversion rates
  - ROI by list source family (spend vs. assignment-fee revenue)
  - conversion rate by county
  - lead volume & conversions over time

In:  data/synthetic_leads_clean.csv
Out: figures/*.png, outputs/kpi_summary.csv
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
BLUE, AMBER, GREEN, PURPLE, SLATE = "#2563eb", "#f59e0b", "#16a34a", "#7c3aed", "#334155"

df = pd.read_csv("data/synthetic_leads_clean.csv")

# ---- assumed acquisition cost per lead by source (marketing model) ---------
# Illustrative but realistic for wholesaling (list acquisition + skip tracing +
# direct mail + dialer/labor amortized per lead). In a real project these come
# from the marketing/expenses sheet. At ~5% conversion these imply a
# cost-per-deal of roughly $1,800-$3,300, which is a believable range.
cost_per_lead = {
    "Foreclosure": 165.0, "Probate": 150.0, "Tax Delinquent": 120.0,
    "Absentee Owner": 95.0, "High Equity": 90.0, "Other/Unmapped": 130.0,
}

# ============================================================================
# 1. FUNNEL
# ============================================================================
stages = ["Leads", "Contacted", "Appointment", "Under Contract", "Sold"]
counts = [
    len(df),
    int(df["reached_contact"].sum()),
    int(df["reached_appointment"].sum()),
    int(df["reached_contract"].sum()),
    int(df["converted"].sum()),
]
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(stages[::-1], counts[::-1], color=[GREEN, PURPLE, AMBER, BLUE, SLATE][::-1])
for b, c in zip(bars, counts[::-1]):
    ax.text(b.get_width() + 15, b.get_y() + b.get_height()/2, f"{c:,}", va="center")
ax.set_title("Acquisition Funnel (synthetic data)")
ax.set_xlabel("Leads")
plt.tight_layout(); plt.savefig("figures/funnel.png"); plt.close()

step_rates = [f"{stages[i+1]}: {counts[i+1]/counts[i]*100:4.1f}% of {stages[i]}"
              for i in range(len(stages)-1)]
print("Funnel step conversion:")
for r in step_rates: print("  " + r)

# ============================================================================
# 2. ROI BY SOURCE FAMILY
# ============================================================================
g = df.groupby("list_family")
roi = pd.DataFrame({
    "leads": g.size(),
    "sold": g["converted"].sum(),
    "revenue": g["assignment_fee"].sum(min_count=1).fillna(0),
})
roi["cost_per_lead"] = roi.index.map(cost_per_lead)
roi["spend"] = roi["leads"] * roi["cost_per_lead"]
roi["conv_rate_%"] = (roi["sold"] / roi["leads"] * 100).round(1)
roi["ROI_%"] = ((roi["revenue"] - roi["spend"]) / roi["spend"] * 100).round(0)
roi["cost_per_deal"] = (roi["spend"] / roi["sold"].replace(0, np.nan)).round(0)
roi = roi.sort_values("ROI_%", ascending=False)
print("\nROI by source family:\n", roi[["leads","sold","conv_rate_%","spend","revenue","ROI_%"]])

fig, ax = plt.subplots(figsize=(8.5, 4.5))
colors = [GREEN if v >= 0 else "#dc2626" for v in roi["ROI_%"]]
ax.bar(roi.index, roi["ROI_%"], color=colors)
ax.axhline(0, color=SLATE, lw=1)
ax.set_title("Return on Investment by Lead Source (synthetic)")
ax.set_ylabel("ROI %"); plt.xticks(rotation=25, ha="right")
for i, v in enumerate(roi["ROI_%"]):
    ax.text(i, v + (20 if v >= 0 else -40), f"{v:.0f}%", ha="center")
plt.tight_layout(); plt.savefig("figures/roi_by_source.png"); plt.close()

# ============================================================================
# 3. CONVERSION RATE BY COUNTY
# ============================================================================
cty = df[df["county"].isin(["Hamilton","Butler","Warren","Clermont"])] \
        .groupby("county")["converted"].agg(["mean","size"])
cty["mean"] *= 100
cty = cty.sort_values("mean", ascending=False)
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(cty.index, cty["mean"], color=BLUE)
ax.set_title("Conversion Rate by County (synthetic)")
ax.set_ylabel("% of leads sold")
for i, (v, n) in enumerate(zip(cty["mean"], cty["size"])):
    ax.text(i, v + 0.1, f"{v:.1f}%\n(n={n})", ha="center", fontsize=9)
plt.tight_layout(); plt.savefig("figures/conversion_by_county.png"); plt.close()

# ============================================================================
# 4. LEADS & CONVERSIONS OVER TIME
# ============================================================================
ts = df.groupby("month").agg(leads=("lead_id","count"),
                             sold=("converted","sum")).reset_index()
ts = ts.sort_values("month")
fig, ax = plt.subplots(figsize=(9.5, 4))
ax.plot(ts["month"], ts["leads"], marker="o", color=BLUE, label="Leads added")
ax.plot(ts["month"], ts["sold"], marker="s", color=GREEN, label="Deals closed")
ax.set_title("Lead Volume and Conversions Over Time (synthetic)")
ax.set_ylabel("Count"); plt.xticks(rotation=45, ha="right"); ax.legend()
plt.tight_layout(); plt.savefig("figures/trend_over_time.png"); plt.close()

# ---- KPI summary export ----------------------------------------------------
roi.round(1).to_csv("outputs/kpi_summary.csv")
print("\nSaved figures/*.png and outputs/kpi_summary.csv")
print(f"Overall: {len(df):,} leads | {int(df['converted'].sum())} deals | "
      f"{df['converted'].mean()*100:.1f}% conversion | "
      f"total revenue ${df['assignment_fee'].sum(min_count=1):,.0f}")
