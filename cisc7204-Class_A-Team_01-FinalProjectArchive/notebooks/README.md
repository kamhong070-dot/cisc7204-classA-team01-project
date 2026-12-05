# Jupyter Notebooks

Run from the `notebooks/` folder so that relative paths resolve. Four notebooks, in run order.

| # | File | What it does | Inputs | Needs internet |
|---|---|---|---|---|
| 01 | `01_RQ1_data_preparation.ipynb` | Builds `RQ1.csv` from the three raw monthly sources. | `../data/raw/` | Yes, live DSEC / DICJ endpoints |
| 02 | `02_RQ2_data_preparation.ipynb` | Builds `RQ2.csv` from the DSEC time-series Web Service. | `../data/raw/` | Yes, live DSEC Web Service |
| 03 | `03_EDA_correlation.ipynb` | Data quality, descriptive statistics, seasonality, outliers, pre/post comparison, Pearson/Spearman and detrended correlations, eight static figures, key-number archive. | `../data/RQ1.csv`, `../data/RQ2.csv` | No (verified static values are used as fallback) |
| 04 | `04_regression_evaluation.ipynb` | Displays coefficients, chronological test metrics, residual diagnostics, integration audit and report wording. Re-runs `../modeling/extend.py`. | `../modeling/results/`, `../modeling/extend.py` | No |

`01` and `02` are only needed to re-collect the official sources. The frozen CSVs in `../data/` are already verified and are what every other notebook reads.

## Cairo visual-design questions

The assignment requires five questions answered in **markdown cells** in the notebook that carries the storytelling visuals. They are in two places:

- `03_EDA_correlation.ipynb` → section **9A. Visual design justification (Alberto Cairo)**, immediately after the figure gallery. Covers Figures 1, 4, 7, 8 and `dashboard/dashboard.html`.
- `04_regression_evaluation.ipynb` → section **Residual diagnostics — visual design (Cairo's five qualities)**, immediately after `diagnostics.png` is displayed.

