# Codebook — CISC7204 Class A Team 01

This is the variable and methods dictionary for **Assessing the Economic Contribution of Tourism and Gaming Sectors in Macao**. It explains every column in the master tables, every derived variable, the model terms and every output table. Units matter here: several columns share a name pattern but not a unit.

## 1. Conventions

| Item | Rule |
|---|---|
| Currency | MOP (Macao pataca). `mn` = million, `k` = thousand. |
| Encoding | CSVs from the DSEC pipeline use UTF-8 with BOM (`utf-8-sig`). |
| Periods | `Pre` = 2018-01–2019-12 (n=24); `Pandemic` = 2020-01–2022-12 (n=36, background only); `Post` = 2023-01–2024-12 (n=24). |
| Primary sample | Pre + Post, 48 months. The 36 pandemic months stay in the source file but are excluded from the interaction model. |
| Missing data | None. No imputation, no deleted outliers. |
| Figures | Static PNGs in `../visuals/`; interactive dashboard in `../dashboard/dashboard.html`. |

## 2. `data/RQ1.csv` — monthly master table (84 rows)

| Column | Type | Unit | Meaning |
|---|---|---|---|
| `year_month` | str `YYYY-MM` | month | Month key, 2018-01 to 2024-12, one row per month. |
| `visitor_arrivals` | int | person-times / month | Cross-border visitor arrivals. Not unique people. |
| `hotel_occupancy` | float | % | Hotel establishment occupancy rate. |
| `gaming_revenue` | int | MOP million / month | Gross gaming revenue (GGR). Aggregate, not tourist spend. |

Sources: `data.gov.mo` DSEC APIs (arrivals, occupancy), DICJ monthly reports (GGR). Raw files: `data/raw/visitor_arrivals.json`, `hotel_occupancy.json`, `gambling_income.json`.

## 3. `data/RQ2.csv` — annual master table (7 rows)

| Column | Unit | DSEC indicator | Meaning |
|---|---|---|---|
| `year` | year | — | 2018–2024. |
| `total_income` | MOP million | 60854 | **GDP at current producers' prices, production approach.** Not total sector revenue. |
| `gaming_income` | MOP million | 1051 | Games of chance gross revenue (operating receipts). |
| `restaurant_income` | MOP thousand | 30095 | Food & beverage survey revenue (operating receipts). |
| `retail_income` | MOP thousand | 8579 | Retail survey receipts. Pure retail, unlike the combined GVA category. |
| `total_employment` | thousand persons | 11154 | Total employment. |
| `gaming_employment` | thousand persons | — | Gaming sector employment. |
| `restaurant_employment` | thousand persons | — | Food & beverage employment. |
| `retail_employment` | thousand persons | — | Retail employment. |

Raw files: `data/raw/income_data.csv`, `employment_data.csv`. Full official names and tree paths are in `data/derived/eda/rq2_indicator_metadata.csv`.

**Critical rule.** `gaming_income / total_income` is **not** a GDP contribution: the numerator is gross receipts and the denominator is GDP. Sector GDP shares use gross value added (GVA): indicators 60247 (gaming), 60238 (food & beverage), 60236 (wholesale & retail, **combined** category). Those shares live in `data/derived/eda/rq2_gdp_gva_shares.csv`.

## 4. Derived variables (`notebooks/03`)

| Column | Definition | Note |
|---|---|---|
| `date`, `year`, `month` | Parsed from `year_month`. | `date` is month start. |
| `period` | Categorical Pre / Pandemic / Post. | Ordered. |
| `ggr_per_arrival` | `gaming_revenue * 1e6 / visitor_arrivals` | MOP per arrival. Intensity ratio, **not** per-tourist gambling spend. |
| `log_visitors`, `log_ggr` | Natural log of arrivals and GGR. | Model inputs `lv`, `ly`. |
| `dlog_visitors`, `dlog_ggr` | Full-sample first difference of the logs. | Contains the 2022-12 → 2023-01 regime jump; **not** the main specification. |
| `dlog_visitors_wp`, `dlog_ggr_wp` | First difference **within** each period. | Main differencing convention; no cross-regime jump. |
| `seasonal_index` | Month-of-year index with period mean = 100. | Computed separately for Pre and Post. |
| `post` | 1 for Post months, 0 for Pre months. | Interaction dummy. |
| `trend` | Cumulative count within each period. | Period-specific linear trend control. |
| `month` (model) | Calendar month as `C(month)`. | Month-effects specification. |

## 5. Model specifications (`modeling/analyze.py`, `modeling/extend.py`)

Dependent variable: `ly = log(gaming_revenue)`. Main regressor: `lv = log(visitor_arrivals)`.

| Name in `extended_coefficients.csv` | Formula |
|---|---|
| `interaction` | `ly ~ lv * post` (primary) |
| `seasonal` | `ly ~ lv * post + C(month)` |
| `period_trends` | `ly ~ lv * post + trend * post` |
| `occupancy` | `ly ~ lv * post + hotel_occupancy` |
| `trends_occupancy` | `ly ~ lv * post + trend * post + hotel_occupancy` |
| `exclude_restart_JanFeb2023` | `interaction`, dropping 2023-01 and 2023-02 (sensitivity only) |
| `within_period_log_changes` | `dy ~ dv * post`, from within-period log differences |

Inference: Newey–West score covariance summed **within** regimes (3 lags, finite-sample correction, t inference), so 2019-12 and 2023-01 are never treated as adjacent months. `se`, `p`, `low`, `high` are 95% intervals. The legacy `coefficients.csv` keeps the older row-order HAC standard errors for reproducibility only; do not mix its p-values with `extended_coefficients.csv`.

Chronological tests in `extended_test_metrics.csv`: splits `2018->2019`, `2023->2024`, `pre+2023->2024`; models `visitors`, `visitors_occupancy`, `last_training_value`. `MAE` / `RMSE` are in MOP million. Back-transformed forecasts use a smearing factor from training residuals. Predictors for the test month are observed, so this is **conditional prediction**, not an advance forecast. Negative test `R2` is kept and reported.

## 6. Output table index

| Table | Key columns | What to read from it |
|---|---|---|
| `data/derived/eda/descriptive_stats_rq1.csv` | period, variable, mean, sd, cv | Period profiles. |
| `period_comparison.csv` | variable, change, p, effect size | Pre vs Post Welch t / MWU / Cohen's d / bootstrap CI. |
| `seasonal_indices.csv`, `seasonality_tests.csv`, `seasonal_decomposition.csv` | month, variable, seasonal_index | Seasonality by regime. |
| `outliers_iqr_zscore.csv`, `outliers_mom_growth.csv` | month, flag class | Outliers are kept, classified A/B/C; no observation removed. |
| `correlations_rq1.csv`, `correlations_detrended.csv`, `correlations_rq2.csv` | r, p, n | Pearson / Spearman by period. |
| `correlation_change_tests.csv` | `pre_r`, `post_r`, `fisher_z`, `p_two_sided` | Fisher z tests of the pre/post difference, including within-period changes and detrending. |
| `rq2_gdp_gva_shares.csv` | `gva_*_mop_mn`, `*_share_of_gdp_pct` | **Correct** sector GDP shares. |
| `rq2_indicator_metadata.csv` | field, indicator_id, official_name_en, unit, note | Official definitions and the receipts-vs-GVA distinction. |
| `data_verification_notes.json`, `key_numbers.json` | free-form | Source checks and the archived headline numbers. |
| `data/derived/dashboard/rq2_sensitivity.csv` | sector, outcome, elasticity, low, high | Six annual log–log slopes with HC3 95% intervals (n=7). Fixed full-sample results. |
| `data/derived/dashboard/dashboard.json` | — | Browser-side data for the single-file dashboard. |
| `data/derived/regression/*.csv` | see Section 5 | Model outputs. `ref_*` files are the RQ2 reference tables. |
| `modeling/results/*.txt` | — | Human-readable period, pooled, interaction and seasonal summaries. |

## 7. Interpretation limits

- All estimates are contemporaneous associations. Nothing here identifies a causal effect of tourists on GGR or GDP.
- The apparent pre/post increase in the level relationship is sensitive to trend treatment. Within-period changes (0.677 vs 0.656, p = 0.90) and period-trend controls (0.172, p = 0.199) do not support a robust structural change.
- Full-sample r = 0.960 is a pooling artefact. Do not quote it.
- The full-sample `ggr_per_arrival` explosion during 2020–2022 comes from a near-zero denominator. Do not interpret it.
- Annual RQ2 has n = 7. Wholesale & retail GVA and employment are combined categories.
- No nationality × GGR series exists, so the proposed nationality bar chart was not produced.
- Open source discrepancies, recorded but not patched: 2022-07 occupancy 38.8% (API) vs 38.1% (press release); 2018 GDP minus total GVA minus import duties = −1 MOP million.
