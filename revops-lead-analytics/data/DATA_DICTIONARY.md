# Data Dictionary — `synthetic_leads_clean.csv`

**This dataset is 100% synthetic.** It was generated to match the *aggregate
statistical shape* of a real lead pipeline (county mix, property-value quartiles,
phone counts, funnel drop-off rates) and contains **no real people, addresses,
phone numbers, or records of any kind.** See `src/01_generate_synthetic_data.py`
for the generator and the project README for the privacy rationale.

| Column | Type | Description | Notes |
|---|---|---|---|
| `lead_id` | string | Synthetic lead identifier (`SYN-#####`) | Unique after dedup |
| `date_added` | date | Date the lead entered the pipeline | 18-month span |
| `county` | string | Property county | Hamilton / Butler / Warren / Clermont / Unknown / Other (out of market) |
| `list_name` | string | Original (messy) campaign list name | High-cardinality; kept for traceability |
| `list_family` | string | Source family recovered from `list_name` | Foreclosure / Probate / Tax Delinquent / Absentee Owner / High Equity / Other |
| `property_type` | string | Structure type | Single Family, Duplex, etc. |
| `year_built` | float | Year built | ~60% missing (as in source) |
| `bedrooms` / `bathrooms` | float | Room counts | ~60% missing |
| `sqft` | float | Living area | ~60% missing |
| `estimated_value` | float | Modeled market value (USD) | Parsed from `$`/comma strings |
| `last_sale_price` | float | Prior sale price (USD) | ~58% missing |
| `equity_pct` | float | Estimated equity % | Parsed from `%` strings |
| `total_taxes` | float | Annual property tax (USD) | — |
| `phones_on_file` | int | Count of phone numbers on file | No numbers stored — count only |
| `phone_connected` | bool | Any phone marked connected | — |
| `investor_ai_score` | float | Off-market investor score (0–100) | — |
| `status` | string | Canonical pipeline status | New, Follow Up, Appointment Set, Under Contract, Sold, Not Interested, Dead Lead |
| `stage_rank` | int | Numeric funnel rank (0–4) | Derived from `status` |
| `reached_contact` | bool | Lead was worked past "New" | Derived |
| `reached_appointment` | bool | Reached Appointment Set or beyond | Derived |
| `reached_contract` | bool | Reached Under Contract or beyond | Derived |
| `converted` | bool | Reached Sold | Modeling target |
| `assignment_fee` | float | Wholesale revenue on closed deals (USD) | Populated only where `converted` |
| `month` | string | `YYYY-MM` of `date_added` | For time-series |

**Deliberate data-quality issues in the RAW file** (`synthetic_leads_raw.csv`),
fixed by `02_clean_and_standardize.py`: duplicate rows, 28 inconsistent status
spellings, 1,400+ messy list names, dollar/percent values stored as strings,
county casing/whitespace and out-of-market strays, and ~60% missingness on
property attributes.

---

# Data Dictionary — `synthetic_phones.csv`

One row per phone per lead. Mirrors the real export's `Phone Type / Phone Status /
Phone Is Connected` columns — but stores **no phone numbers**, only categorical
quality attributes. Used by `04_phone_quality.py`.

| Column | Type | Description | Values |
|---|---|---|---|
| `lead_id` | string | Foreign key to the leads table | `SYN-#####` |
| `phone_slot` | int | Which phone slot for that lead | 1..n |
| `phone_type` | string | Line type | Mobile / Landline / VOIP |
| `phone_status` | string | Verification status | Correct / Wrong / Unknown / DNC |
| `is_connected` | bool | Whether a dial connected | true / false |

Quality rates are calibrated so Mobile > Landline > VOIP on both correctness and
connection, and DNC lines never connect — matching real skip-trace behavior.
