"""Builds the weather-variable catalog (label / day-window / season-stage)
that powers the Growing Season check-in feature.

This deliberately does NOT fit a regression to estimate each weather
variable's yield effect. Weather in this dataset takes only 6 distinct
values in the entire 2,789-row dataset -- one fixed reading per Agriblock,
with no per-farm or per-season variation (verified: grouping any weather
column by Agriblock gives nunique()==1 within every block, and
df[weather_cols].drop_duplicates() has exactly 6 rows, matching the 6
Agriblocks). That means at most ~5 independent block-level parameters are
identifiable from this data at all, regardless of whether Agriblock is
included as a separate term -- nowhere near enough to support 24 individual
weather coefficients. An earlier version of this file fit
yield ~ Hectares + Agriblock + Variety + SoilTypes + Nursery + all 24
weather variables in one OLS and reported each weather coefficient's
p-value; that design matrix had a condition number of ~4e18 (effectively
singular) precisely because of this collinearity, so those per-variable
estimates were not statistically meaningful, and the check-in feature's
"estimated yield impact" numbers built on top of them weren't either.

Instead, the check-in feature (see app/season.py) compares a farmer's
observed value to their peer group's historical average (already computed
in group_stats.json) and reports the gap descriptively, with no fitted
yield-impact number attached.

Run from the repo root:
    backend/.venv/bin/python analysis/weather_impact.py
"""
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = REPO_ROOT / "backend" / "app" / "data" / "weather_impact.json"

# (raw column name, UI label, days, stage index 0-3)
WEATHER_VARS = [
    ("30DRain( in mm)", "Rainfall", "0-30", 0),
    ("Min temp_D1_D30", "Min temperature", "1-30", 0),
    ("Max temp_D1_D30", "Max temperature", "1-30", 0),
    ("Inst Wind Speed_D1_D30(in Knots)", "Wind speed", "1-30", 0),
    ("Relative Humidity_D1_D30", "Relative humidity", "1-30", 0),
    ("30_50DRain( in mm)", "Rainfall", "30-50", 1),
    ("Min temp_D31_D60", "Min temperature", "31-60", 1),
    ("Max temp_D31_D60", "Max temperature", "31-60", 1),
    ("Inst Wind Speed_D31_D60(in Knots)", "Wind speed", "31-60", 1),
    ("Relative Humidity_D31_D60", "Relative humidity", "31-60", 1),
    ("51_70DRain(in mm)", "Rainfall", "51-70", 2),
    ("Min temp_D61_D90", "Min temperature", "61-90", 2),
    ("Max temp_D61_D90", "Max temperature", "61-90", 2),
    ("Inst Wind Speed_D61_D90(in Knots)", "Wind speed", "61-90", 2),
    ("Relative Humidity_D61_D90", "Relative humidity", "61-90", 2),
    ("71_105DRain(in mm)", "Rainfall", "71-105", 3),
    ("Min temp_D91_D120", "Min temperature", "91-120", 3),
    ("Max temp_D91_D120", "Max temperature", "91-120", 3),
    ("Inst Wind Speed_D91_D120(in Knots)", "Wind speed", "91-120", 3),
    ("Relative Humidity_D91_D120", "Relative humidity", "91-120", 3),
]

STAGE_NAMES = ["Stage 1 (planting & establishment)", "Stage 2 (vegetative/tillering)",
               "Stage 3 (reproductive/flowering)", "Stage 4 (ripening)"]


def main() -> None:
    variables = [
        {
            "column": col,
            "label": label,
            "days": days,
            "stage": stage,
            "stage_name": STAGE_NAMES[stage],
        }
        for col, label, days, stage in WEATHER_VARS
    ]

    payload = {
        "note": (
            "Descriptive catalog only -- no fitted yield-impact coefficient. "
            "Weather in this dataset varies only at the Agriblock level (6 "
            "distinct readings total, no per-farm or per-season variation), "
            "which isn't enough data to support a statistically defensible "
            "per-variable causal estimate. The check-in feature compares an "
            "observed value to the farmer's peer group's historical average "
            "and reports the gap directly, without claiming a specific "
            "yield impact."
        ),
        "variables": variables,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2))
    print(f"Wrote {len(variables)} weather variables to {OUT_PATH}")


if __name__ == "__main__":
    main()
