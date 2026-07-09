# RevOps Lead Analytics: Cleaning a Messy Real-Estate Pipeline & Measuring Source ROI

> An end-to-end analytics project on a real-estate wholesaling lead pipeline: take a
> messy CRM-style export, engineer it into an analysis-ready dataset, and answer the
> two questions acquisitions teams actually care about — **where do leads leak in the
> funnel, and which lead sources return the most per dollar?**

> ### ⚠️ Built entirely on synthetic data
> This project uses a **fully synthetic dataset generated to mirror the statistical
> shape** of a real pipeline (county mix, property-value quartiles, phone counts,
> funnel drop-off). It contains **no real people, addresses, phone numbers, or
> records.** Real distressed-property data is sensitive personal information and is
> never appropriate for a public portfolio. All figures below are illustrative of the
> **method**, not real business results. See `src/01_generate_synthetic_data.py`.

---

## Why this project

Real-estate acquisition pipelines generate large, messy lead files: inconsistent
statuses typed by different callers, hundreds of campaign-coded list names, dollar
values stored as text, duplicates, and heavy missingness. Before any analysis is
possible, that data has to be engineered into shape — and then it can drive real
operating decisions about marketing spend.

This repo shows both halves: **the data engineering** (the unglamorous 80%) and
**the RevOps analysis** (the decision-useful 20%).

## Pipeline

```
01_generate_synthetic_data.py   ->  data/synthetic_leads_raw.csv     (deliberately messy)
                                    data/synthetic_phones.csv        (phone-level table)
02_clean_and_standardize.py     ->  data/synthetic_leads_clean.csv   (analysis-ready)
                                    outputs/cleaning_report.txt       (every fix, logged)
03_analysis_funnel_roi.py       ->  figures/*.png, outputs/kpi_summary.csv
04_phone_quality.py             ->  figures/phone_*.png, outputs/phone_kpi_summary.csv
                                    outputs/dial_priority_tiers.csv   (call-first list)
```

## What the cleaning step fixes (before ➜ after)

| Issue in raw export | Fix |
|---|---|
| 70 duplicate lead rows | De-duplicated on `lead_id` |
| 28 status spellings (`not_interested`, `not interested`, `push to podio`, …) | Collapsed to 7 canonical funnel stages |
| 1,400+ campaign list names | Recovered into 6 source families via pattern matching |
| Values like `"$240,000"`, `"79%"` | Parsed to numbers |
| County casing/whitespace + out-of-market strays | Normalized; out-of-market flagged |
| ~60% missing property attributes | Documented and preserved (not silently imputed) |

## Key findings (synthetic)

- **The funnel leaks earliest at contact.** Only ~57% of leads are ever worked past
  "New"; of those, ~41% reach an appointment. Fixing top-of-funnel contact rate is
  the highest-leverage improvement.
- **Cheaper lists win on ROI.** High-Equity and Absentee-Owner lists return the most
  per dollar (~515–577%), because they convert comparably to Foreclosure/Probate
  lists but cost far less to acquire. Spending more on expensive distress lists is
  not automatically better.
- **Conversion is fairly even across the four core counties**, so source mix —
  not geography — is the bigger ROI lever here.
- **Contact data quality varies sharply by phone type.** Mobile numbers are
  correct ~54% of the time and connect ~39%, versus ~26% correct for VOIP — so
  dialing VOIP lines first wastes caller hours. The phone step turns this into a
  ranked call-first list: ~45% of leads land in Tier 1 (a correct, connected
  mobile on file), so callers can work the highest-probability contacts first.

![Funnel](figures/funnel.png)
![ROI by source](figures/roi_by_source.png)
![Dial priority tiers](figures/phone_dial_tiers.png)

## Repository structure

```
revops-lead-analytics/
├── README.md
├── requirements.txt
├── data/
│   ├── synthetic_leads_raw.csv      # messy (generated)
│   ├── synthetic_leads_clean.csv    # cleaned output
│   ├── synthetic_phones.csv         # phone-level table (generated)
│   └── DATA_DICTIONARY.md
├── src/
│   ├── 01_generate_synthetic_data.py
│   ├── 02_clean_and_standardize.py
│   ├── 03_analysis_funnel_roi.py
│   └── 04_phone_quality.py
├── figures/                         # generated charts
└── outputs/
    ├── cleaning_report.txt
    ├── kpi_summary.csv
    ├── phone_kpi_summary.csv
    └── dial_priority_tiers.csv
```

## How to run

```bash
pip install -r requirements.txt
python src/01_generate_synthetic_data.py
python src/02_clean_and_standardize.py
python src/03_analysis_funnel_roi.py
python src/04_phone_quality.py
```

## Skills demonstrated

Data engineering (deduplication, type parsing, categorical standardization, entity
recovery from high-cardinality text) · funnel and conversion analysis · marketing
ROI / cost-per-deal modeling · segmentation by source and geography · contact-data
quality KPIs and dial prioritization · time-series reporting · reproducible,
documented pipelines · **data governance** (synthetic-data approach to a
privacy-sensitive domain).

## About

Built by Mark Anthony Nene as a methodology demonstration inspired by real
data-operations work in real-estate acquisitions, reconstructed on synthetic data so
no private or personal information is exposed.
