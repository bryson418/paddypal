"""Precompute yield-per-hectare benchmark statistics grouped by
(Agriblock, Variety, Soil Types, Nursery), plus reference weather/input-recipe
data, for the FastAPI backend to serve. Run from the repo root:

    python3 analysis/train_model.py
"""
import json
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "paddydataset.csv"
OUT_PATH = REPO_ROOT / "backend" / "app" / "data" / "group_stats.json"

GROUP_COLS = ["Agriblock", "Variety", "Soil Types", "Nursery"]

WEATHER_COLS = [
    "30DRain( in mm)", "30DAI(in mm)",
    "30_50DRain( in mm)", "30_50DAI(in mm)",
    "51_70DRain(in mm)", "51_70AI(in mm)",
    "71_105DRain(in mm)", "71_105DAI(in mm)",
    "Min temp_D1_D30", "Max temp_D1_D30",
    "Min temp_D31_D60", "Max temp_D31_D60",
    "Min temp_D61_D90", "Max temp_D61_D90",
    "Min temp_D91_D120", "Max temp_D91_D120",
    "Inst Wind Speed_D1_D30(in Knots)", "Inst Wind Speed_D31_D60(in Knots)",
    "Inst Wind Speed_D61_D90(in Knots)", "Inst Wind Speed_D91_D120(in Knots)",
    "Relative Humidity_D1_D30", "Relative Humidity_D31_D60",
    "Relative Humidity_D61_D90", "Relative Humidity_D91_D120",
]

# Fixed universal per-hectare input recipe (verified constant across all rows).
RECIPE_COLS = [
    "Seedrate(in Kg)", "LP_Mainfield(in Tonnes)", "DAP_20days",
    "Weed28D_thiobencarb", "Urea_40Days", "Potassh_50Days",
    "Micronutrients_70Days", "Pest_60Day(in ml)",
]

PERCENTILES = [0.10, 0.25, 0.50, 0.75, 0.90]


def percentile_breakpoints(series: pd.Series) -> dict:
    q = series.quantile(PERCENTILES)
    return {
        "p10": round(q[0.10], 1),
        "p25": round(q[0.25], 1),
        "p50": round(q[0.50], 1),
        "p75": round(q[0.75], 1),
        "p90": round(q[0.90], 1),
        "min": round(series.min(), 1),
        "max": round(series.max(), 1),
    }


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    df.columns = [c.strip() if c.strip() in {"Hectares"} else c for c in df.columns]
    df = df.rename(columns={"Hectares ": "Hectares"})

    df["yield_per_ha"] = df["Paddy yield(in Kg)"] / df["Hectares"]

    # Sanity check: confirm the recipe columns really are constant per hectare,
    # since the API design assumes there's nothing to learn there.
    for col in RECIPE_COLS:
        per_ha = (df[col] / df["Hectares"]).round(3)
        assert per_ha.nunique() == 1, f"{col} is not a constant per-hectare rate: {per_ha.unique()}"

    recipe = {col: round(float(df[col].iloc[0] / df["Hectares"].iloc[0]), 3) for col in RECIPE_COLS}

    groups = []
    for keys, gdf in df.groupby(GROUP_COLS):
        agriblock, variety, soil_type, nursery = keys
        yph = gdf["yield_per_ha"]
        weather = {col: round(float(gdf[col].mean()), 2) for col in WEATHER_COLS}
        groups.append({
            "agriblock": agriblock,
            "variety": variety,
            "soil_type": soil_type,
            "nursery": nursery,
            "n": int(len(gdf)),
            "yield_per_ha": percentile_breakpoints(yph),
            "weather": weather,
        })

    assert len(groups) == 72, f"expected 72 groups, got {len(groups)}"
    min_n = min(g["n"] for g in groups)
    assert min_n >= 20, f"group with too few samples: n={min_n}"

    global_yph = df["yield_per_ha"]
    payload = {
        "options": {
            "agriblock": sorted(df["Agriblock"].unique().tolist()),
            "variety": sorted(df["Variety"].unique().tolist()),
            "soil_type": sorted(df["Soil Types"].unique().tolist()),
            "nursery": sorted(df["Nursery"].unique().tolist()),
        },
        "recipe": recipe,
        "global_yield_per_ha": percentile_breakpoints(global_yph),
        "groups": groups,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2))

    print(f"Wrote {len(groups)} groups to {OUT_PATH}")
    print(f"Group sizes: min={min_n}, max={max(g['n'] for g in groups)}, "
          f"median={sorted(g['n'] for g in groups)[len(groups)//2]}")
    print(f"Fixed recipe (per hectare): {recipe}")
    print("Example group:", json.dumps(groups[0], indent=2))


if __name__ == "__main__":
    main()
