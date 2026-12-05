# CISC7204 Final Project Archive — Class A, Team 01

**Project:** Assessing the Economic Contribution of Tourism and Gaming Sectors in Macao
**Course:** CISC7204 Data Science and Data Visualization
**Archive name:** `cisc7204-Class_A-Team_01-FinalProjectArchive.zip`

This folder is exactly what `cisc7204-Class_A-Team_01-FinalProjectArchive.zip` unpacks into.

## What we did

We used official Macao statistics for 2018–2024 and asked two questions.

- **RQ1.** Did the association between visitor arrivals and gross gaming revenue (GGR) change after the pandemic?
- **RQ2.** How large are the gaming, food & beverage, and wholesale & retail shares of GDP and employment?

Our conclusion is deliberately cautious. Monthly GGR fell 31.2% between the pre (2018–2019) and post (2023–2024) periods, while arrivals fell 16.0%; by 2024 arrivals were back to 88.6% of 2019 but GGR only to 77.5%. In levels the visitor–GGR correlation rises from 0.378 to 0.858, but within-period month-on-month changes give 0.677 vs 0.656 (Fisher p = 0.90), and the regression interaction loses significance once separate period trends are controlled (0.484, p = 0.0029 → 0.172, p = 0.199). So we report a positive short-run co-movement in both periods, **not** a robust structural increase. For RQ2 we corrected an early mistake: `total_income` is GDP by the production approach, while the sector figures are operating receipts. GDP shares must use gross value added (GVA), not receipts. Gaming's GVA share was 50.8% (2018), 14.7% (2022) and 43.3% (2024).

Correlation is not causation. We never claim tourist spending is a measured share of GGR.

## 1. Folder map

| Path | Contents |
|---|---|
| `README.md` | This file: contents, installation, test-run, reproduction order. |
| `requirements.txt` | Python dependencies for the whole archive. |
| `data/` | Full data sets: two master CSVs, five raw source files, and all derived result tables. See `data/README.md`. |
| `notebooks/` | Four Jupyter notebooks, numbered in run order. See `notebooks/README.md`. |
| `codebook/` | `CODEBOOK.md` (variable dictionary, units, model terms, output tables). |
| `visuals/` | All still figures used to tell the story, grouped by workstream. See `visuals/README.md`. |
| `dashboard/` | Full interactive dashboard: `dashboard.html` (offline, no install), the Dash source, build scripts, its own data snapshot and figures. |
| `modeling/` | Regression scripts (`analyze.py`, `extend.py`), full result tables, and the RQ2 reference tables. |

`dashboard/data/` and `modeling/data/` are working copies kept so those components run on their own. The master data live in `data/`.

## 2. Deliverables checklist

| Course requirement | Where it is |
|---|---|
| README + installation / test-run guide | `README.md`, Sections 3–5 |
| Data sets with short description | `data/`, `data/README.md` |
| Jupyter Notebooks (IPYNBs) | `notebooks/` |
| Codebook | `codebook/CODEBOOK.md` |
| Visuals | `visuals/`, `dashboard/dashboard.html` |
| Cairo's five questions, as **markdown cells in a notebook** | `notebooks/03_EDA_correlation.ipynb` (section 9A) and `notebooks/04_regression_evaluation.ipynb` |
| GitHub URL of the public repository | Section 7 |
| Zip that unpacks into one folder | `cisc7204-Class_A-Team_01-FinalProjectArchive.zip` unpacks into this folder |

## 3. Install

Python 3.11 is recommended. From the archive root:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python -m ipykernel install --user --name cisc7204
```

The offline dashboard needs **no install at all**. Open `dashboard/dashboard.html` in a browser.

## 4. Test-run

**A. Static dashboard (fastest check).** Double-click `dashboard/dashboard.html`. It works offline and contains all four navigation sections and all eight model figures.

**B. Interactive Dash app.**

```bash
cd dashboard
python dash_app.py
```

Open `http://127.0.0.1:7860`. Requires `dash`, `plotly`, `pandas`, `numpy`.

**C. Notebooks.**

```bash
cd notebooks
jupyter lab
```

Run `01` and `02` only if you want to re-download the official sources (they need internet). Everything else works offline from the supplied CSVs. `03` writes fresh tables and figures into `notebooks/output/`; its markdown figure links point to `visuals/eda/`. `04` reads `modeling/results/` and re-runs `modeling/extend.py`.

**D. Rebuild the model results from scratch.**

```bash
cd modeling
python extend.py
```

`extend.py` calls `analyze.py` first, then writes `results/extended_coefficients.csv` and `results/extended_test_metrics.csv`. Input is `modeling/data/RQ1.csv`; no login or API call is needed.

**E. Rebuild the single-file dashboard** after replacing any CSV in `dashboard/data/`:

```bash
cd dashboard
python build_data.py
python build_standalone.py
```

## 5. Reproduction order

1. `data/RQ1.csv`, `data/RQ2.csv` — the frozen master tables (already verified: 84 consecutive months, 7 years, no missing months).
2. `notebooks/01`, `notebooks/02` — optional re-collection from DSEC / DICJ into `data/raw/` and then `data/`.
3. `notebooks/03` — EDA, seasonality, outliers, correlations, the eight static figures.
4. `modeling/analyze.py` + `modeling/extend.py`, then `notebooks/04` — regression, robustness, chronological tests, diagnostics.
5. `dashboard/build_data.py` + `dashboard/build_standalone.py` — the storytelling dashboard.

## 6. Units and known limits

- Arrivals are **person-times**, not unique visitors. GGR is **gross gaming revenue in MOP million**, not value added and not tourist spending.
- `ggr_per_arrival` is GGR per arrival. It is an intensity ratio, **not** per-tourist gambling expenditure.
- RQ2 sector income columns are **operating receipts** (MOP million or MOP thousand); `total_income` is GDP at current producers' prices by the production approach. Never divide receipts by GDP and call it a GDP share.
- Wholesale & retail GVA and employment are a **combined** category. Do not call it pure retail.
- Periods: Pre = 2018-01–2019-12 (n=24), Pandemic = 2020-01–2022-12 (n=36, background only), Post = 2023-01–2024-12 (n=24).
- We keep every observation, including outliers. Two open source discrepancies are recorded, not patched: hotel occupancy for 2022-07 (38.8% API vs 38.1% press release) and a 1 MOP million 2018 GDP rounding difference.
- No nationality × GGR series exists, so the proposed nationality bar chart was not made. The dashboard shows a visible data-gap notice instead of invented values.

## 7. Public GitHub repository

https://github.com/Tong-Chang/cisc7204-Class_A-Team_01-FinalProjectArchive

## 8. Visual design justification

The course asks five questions about the visuals used to story-tell our findings. We answer all five in **markdown cells**:

- `notebooks/03_EDA_correlation.ipynb`, section **9A**, covers Figures 1, 4, 7 and 8 plus the dashboard.
- `notebooks/04_regression_evaluation.ipynb`, section **Residual diagnostics — visual design**, covers `visuals/regression/diagnostics.png`.
