"""Validate teammate CSV snapshots and prepare the browser data bundle."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def numeric(records, text_fields=()):
    return [
        {key: (value if key in text_fields else float(value)) for key, value in row.items()}
        for row in records
    ]


rq1 = numeric(rows("RQ1.csv"), ("year_month",))
rq2 = numeric(rows("RQ2.csv"))
gva = numeric(rows("rq2_gdp_gva_shares.csv"))
coefficients = numeric(rows("extended_coefficients.csv"), ("model", "term"))
metrics = numeric(rows("extended_test_metrics.csv"), ("split", "model"))
correlations = numeric(rows("correlation_change_tests.csv"), ("pair", "transform"))

assert len(rq1) == 84 and len(rq2) == len(gva) == 7
assert [r["year_month"] for r in rq1] == [f"{y}-{m:02d}" for y in range(2018, 2025) for m in range(1, 13)]
assert [r["year"] for r in rq2] == [r["year"] for r in gva]
assert all(r["visitor_arrivals"] > 0 and r["gaming_revenue"] > 0 and 0 <= r["hotel_occupancy"] <= 100 for r in rq1)
assert all(abs(r["gdp_production_approach_mop_mn"] - q["total_income"]) < 1e-8 for r, q in zip(gva, rq2))
assert all(abs(r["gaming_gva_share_of_gdp_pct"] - 100 * r["gva_gaming_mop_mn"] / r["gdp_production_approach_mop_mn"]) < 1e-9 for r in gva)

# Reproduce the annual log-log associations reported in team PPT slide 12.
# With seven years, HC3 standard errors and a two-sided t(5) interval match
# the team's reported confidence limits. These are associations, not attribution.
annual_visits = {
    int(r["year"]): sum(m["visitor_arrivals"] for m in rq1 if int(m["year_month"][:4]) == int(r["year"]))
    for r in rq2
}
x = [math.log(annual_visits[int(r["year"])]) for r in rq2]
xbar = sum(x) / len(x)
sxx = sum((value - xbar) ** 2 for value in x)
t5_975 = 2.5705818356


def annual_elasticity(label, outcome, source, key):
    y = [math.log(row[key]) for row in source]
    ybar = sum(y) / len(y)
    slope = sum((a - xbar) * (b - ybar) for a, b in zip(x, y)) / sxx
    intercept = ybar - slope * xbar
    residuals = [b - intercept - slope * a for a, b in zip(x, y)]
    leverage = [1 / len(x) + (a - xbar) ** 2 / sxx for a in x]
    hc3_se = math.sqrt(sum((a - xbar) ** 2 * (u / (1 - h)) ** 2
                           for a, u, h in zip(x, residuals, leverage)) / sxx ** 2)
    return {"sector": label, "outcome": outcome, "n": len(x), "elasticity": slope,
            "low": slope - t5_975 * hc3_se, "high": slope + t5_975 * hc3_se}


sensitivity = []
for label, gva_key, employment_key in (
    ("Gaming", "gva_gaming_mop_mn", "gaming_employment"),
    ("Food & beverage", "gva_fb_mop_mn", "restaurant_employment"),
    ("Wholesale & retail", "gva_wholesale_retail_mop_mn", "retail_employment"),
):
    sensitivity.append(annual_elasticity(label, "Value added", gva, gva_key))
    sensitivity.append(annual_elasticity(label, "Employment", rq2, employment_key))

expected = {
    ("Gaming", "Value added"): (0.883, 0.599, 1.168),
    ("Gaming", "Employment"): (0.018, -0.118, 0.153),
    ("Food & beverage", "Value added"): (0.419, 0.290, 0.548),
    ("Food & beverage", "Employment"): (0.014, -0.108, 0.136),
    ("Wholesale & retail", "Value added"): (0.262, 0.048, 0.476),
    ("Wholesale & retail", "Employment"): (-0.023, -0.069, 0.023),
}
for record in sensitivity:
    reported = expected[(record["sector"], record["outcome"])]
    assert all(abs(actual - target) < 0.001 for actual, target in
               zip((record["elasticity"], record["low"], record["high"]), reported))


def regime_fit(records):
    log_visits = [math.log(row["visitor_arrivals"]) for row in records]
    log_ggr = [math.log(row["gaming_revenue"]) for row in records]
    mean_x, mean_y = sum(log_visits) / len(records), sum(log_ggr) / len(records)
    slope = sum((a - mean_x) * (b - mean_y) for a, b in zip(log_visits, log_ggr)) / sum(
        (a - mean_x) ** 2 for a in log_visits)
    return slope, mean_y - slope * mean_x


pre_slope, pre_intercept = regime_fit([r for r in rq1 if 2018 <= int(r["year_month"][:4]) <= 2019])
post_slope, post_intercept = regime_fit([r for r in rq1 if 2023 <= int(r["year_month"][:4]) <= 2024])
rq1_model_summary = {
    "pre_elasticity": pre_slope,
    "post_elasticity": post_slope,
    "at_3m_pct": 100 * (math.exp((post_intercept - pre_intercept)
                                   + (post_slope - pre_slope) * math.log(3_000_000)) - 1),
}
assert abs(rq1_model_summary["pre_elasticity"] - 0.235) < 0.001
assert abs(rq1_model_summary["post_elasticity"] - 0.719) < 0.001
assert abs(rq1_model_summary["at_3m_pct"] + 23.39) < 0.01

with (DATA / "rq2_sensitivity.csv").open("w", encoding="utf-8", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=("sector", "outcome", "n", "elasticity", "low", "high"))
    writer.writeheader()
    writer.writerows(sensitivity)

bundle = {"rq1": rq1, "rq2": rq2, "gva": gva, "coefficients": coefficients,
          "metrics": metrics, "correlations": correlations, "rq2_sensitivity": sensitivity,
          "rq1_model_summary": rq1_model_summary}
(DATA / "dashboard.json").write_text(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
(DATA / "dashboard.js").write_text("window.DASHBOARD_DATA=" + json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print(f"Validated {len(rq1)} monthly and {len(rq2)} yearly rows; wrote browser data bundle")
