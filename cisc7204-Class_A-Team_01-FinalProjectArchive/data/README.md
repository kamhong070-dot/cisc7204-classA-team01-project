# Data Sets — Short Description

All files are official Macao statistics for 2018–2024. We froze two master tables and kept every raw source file so any number can be traced back.

```
data/
├── RQ1.csv                 monthly master table (84 rows)
├── RQ2.csv                 annual master table (7 rows)
├── raw/                    five original source files, unedited
└── derived/
    ├── eda/                EDA result tables and key-number archive
    ├── dashboard/          CSV/JSON snapshot read by the dashboard
    └── regression/         model coefficients, test metrics and reference tables
```

## Master tables

| File | Rows | Grain | What it holds |
|---|---:|---|---|
| `RQ1.csv` | 84 | Month, 2018-01 – 2024-12 | Visitor arrivals, hotel occupancy rate, gross gaming revenue (GGR). No missing or duplicate months. |
| `RQ2.csv` | 7 | Year, 2018 – 2024 | GDP, four sector operating-receipt series, and four employment series. |

Column definitions, units and model terms are in `../codebook/CODEBOOK.md`.

## Sources

| Master column | Source | Raw file |
|---|---|---|
| `visitor_arrivals` | Macao open data platform `data.gov.mo`, DSEC VisitorArrivals API | `raw/visitor_arrivals.json` |
| `hotel_occupancy` | `data.gov.mo`, DSEC HotelEstablishmentOccupancyRate API | `raw/hotel_occupancy.json` |
| `gaming_revenue` | Gaming Inspection and Coordination Bureau (DICJ) monthly statistics | `raw/gambling_income.json` |
| All eight RQ2 income / employment columns | DSEC Time-Series Database Web Service `https://www.dsec.gov.mo/TimeSeriesDatabase.asmx` | `raw/income_data.csv`, `raw/employment_data.csv` |

The two API JSON files state their units directly: person-times and %. The DICJ monthly reports state MOP million. The DSEC Web Service returns value-and-unit pairs; `notebooks/02` parses them into plain numbers.

## Raw files

| File | Format | What it is |
|---|---|---|
| `raw/visitor_arrivals.json` | API response | Monthly visitor arrivals, Chinese period labels. |
| `raw/hotel_occupancy.json` | API response | Monthly hotel occupancy rate, unit %. |
| `raw/gambling_income.json` | Converted DICJ XML | Monthly gross gaming revenue reports, MOP million. |
| `raw/income_data.csv` | DSEC series dump | GDP and sector operating receipts with unit labels. |
| `raw/employment_data.csv` | DSEC series dump | Total and sector employment with unit labels. |

`notebooks/01` and `notebooks/02` rebuild the master tables from these files and from the live official endpoints. Both need internet; the frozen CSVs do not.

## Derived tables

| Folder | Produced by | What it holds |
|---|---|---|
| `derived/eda/` | `notebooks/03` | Descriptive statistics, seasonal indices and tests, outlier flags, Pearson/Spearman and detrended correlations, RQ2 GVA shares, indicator metadata, verification notes, `key_numbers.json`. |
| `derived/dashboard/` | `dashboard/build_data.py` | 2026-11-06 data snapshot: correlation tests, extended coefficients, test metrics, RQ2 GVA shares, annual elasticity sensitivity, `dashboard.json`. |
| `derived/regression/` | `modeling/analyze.py`, `modeling/extend.py` | Coefficients, diagnostics, leave-one-month-out, test predictions and metrics. `ref_*` files are the RQ2 reference tables. |

The same CSVs also sit inside `dashboard/data/` and `modeling/results/`, because those scripts resolve paths relative to their own folder.

## Two things to remember

- `total_income` is **GDP by the production approach at current producers' prices**, not total sector revenue. Dividing `gaming_income` by it does **not** give a GDP contribution. Use `derived/eda/rq2_gdp_gva_shares.csv` (GVA) instead.
- `ggr_per_arrival` is GGR per arrival, an intensity ratio. It is **not** tourist gambling spend per head.
