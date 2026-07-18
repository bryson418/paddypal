import json
from pathlib import Path

from app import data

WEATHER_IMPACT_PATH = Path(__file__).resolve().parent / "data" / "weather_impact.json"
_impact = json.loads(WEATHER_IMPACT_PATH.read_text())
WEATHER_VARIABLES: list[dict] = _impact["variables"]
_VARS_BY_COLUMN = {v["column"]: v for v in WEATHER_VARIABLES}

# Rainfall has a real farmer lever: irrigation or drainage. Everything else
# (temperature, humidity, wind) can't be changed by the farmer -- those get
# an "outside your control" framing instead of invented advice. ("AI" --
# accumulated intensity -- was dropped from the underlying regression
# entirely; see weather_impact.py.)
MOISTURE_LABELS = {"Rainfall"}

# "Rainfall" has an unambiguous unit (mm) that can be converted to a
# water-quantity suggestion (1mm over 1 hectare = 10,000 liters). This is a
# standard water-balance rule of thumb (irrigation substitutes for a rainfall
# shortfall 1:1) -- NOT a fitted coefficient, since irrigation amount isn't a
# column in this dataset at all.
LITERS_PER_HA_PER_MM = 10_000

# (day, recipe_key, display label)
RECIPE_SCHEDULE = [
    (0, "Seedrate(in Kg)", "Seed rate"),
    (0, "LP_Mainfield(in Tonnes)", "Land preparation (main field)"),
    (20, "DAP_20days", "DAP application"),
    (28, "Weed28D_thiobencarb", "Weedicide (thiobencarb)"),
    (40, "Urea_40Days", "Urea application"),
    (50, "Potassh_50Days", "Potash application"),
    (60, "Pest_60Day(in ml)", "Pesticide application"),
    (70, "Micronutrients_70Days", "Micronutrients application"),
]

STAGES = [
    {"stage": 0, "name": "Stage 1 (planting & establishment)"},
    {"stage": 1, "name": "Stage 2 (vegetative/tillering)"},
    {"stage": 2, "name": "Stage 3 (reproductive/flowering)"},
    {"stage": 3, "name": "Stage 4 (ripening)"},
]


def build_schedule(hectares: float) -> list[dict]:
    schedule = []
    for day, key, label in RECIPE_SCHEDULE:
        rate = data.RECIPE[key]
        schedule.append({
            "day": day,
            "label": label,
            "amount": round(rate * hectares, 2),
            "unit": key.split("(in ")[-1].rstrip(")") if "(in " in key else "",
        })
    return schedule


def stage_variables(stage: int) -> list[dict]:
    return [v for v in WEATHER_VARIABLES if v["stage"] == stage]


def build_plan(agriblock: str, variety: str, soil_type: str, nursery: str, hectares: float) -> dict:
    group = data.find_group(agriblock, variety, soil_type, nursery)
    stages = []
    for s in STAGES:
        vars_for_stage = []
        for v in stage_variables(s["stage"]):
            historical_mean = group["weather"].get(v["column"]) if group else None
            vars_for_stage.append({
                "column": v["column"],
                "label": v["label"],
                "days": v["days"],
                "historical_mean": historical_mean,
            })
        stages.append({"stage": s["stage"], "name": s["name"], "variables": vars_for_stage})

    return {
        "schedule": build_schedule(hectares),
        "stages": stages,
        "group_n": group["n"] if group else None,
    }


def check_in(
    agriblock: str, variety: str, soil_type: str, nursery: str, hectares: float,
    stage: int, observed: dict[str, float],
) -> dict:
    group = data.find_group(agriblock, variety, soil_type, nursery)
    results = []
    for column, observed_value in observed.items():
        v = _VARS_BY_COLUMN.get(column)
        if v is None or v["stage"] != stage:
            continue
        historical_mean = group["weather"].get(column) if group else None
        gap = (observed_value - historical_mean) if historical_mean is not None else None
        actionable = v["label"] in MOISTURE_LABELS

        entry = {
            "column": column,
            "label": v["label"],
            "days": v["days"],
            "observed": observed_value,
            "historical_mean": historical_mean,
            "gap": round(gap, 2) if gap is not None else None,
            "actionable": actionable,
            "suggested_water_mm": None,
            "suggested_water_liters": None,
        }

        if gap is None:
            entry["advice"] = "No historical peer-group data available for comparison."
        else:
            direction = "below" if gap < 0 else "above" if gap > 0 else "at"
            comparison = (
                f"{v['label']} was {direction} typical for this stage "
                f"({observed_value:g} vs. a typical {historical_mean:g} for your peer group)."
            )
            if actionable:
                water_note = ""
                if v["label"] == "Rainfall" and gap != 0:
                    water_mm = round(abs(gap), 1)
                    water_liters = round(water_mm * LITERS_PER_HA_PER_MM * hectares, 0)
                    entry["suggested_water_mm"] = water_mm
                    entry["suggested_water_liters"] = water_liters
                    verb = "reduce" if gap > 0 else "increase"
                    water_note = (
                        f" Rule-of-thumb water adjustment (1mm rain ≈ 1mm irrigation, not a "
                        f"fitted estimate): {verb} irrigation by about {water_mm}mm, roughly "
                        f"{water_liters:,.0f} liters across your {hectares}ha."
                    )
                entry["advice"] = comparison + water_note
            else:
                entry["advice"] = (
                    comparison + " This isn't something you can control directly in an open "
                    "field -- shown so you can set expectations, not as an action item."
                )
        results.append(entry)

    return {
        "stage": stage,
        "variables": results,
    }
