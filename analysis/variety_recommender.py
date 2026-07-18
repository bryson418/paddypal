"""A variation on the paper's Seed Selection Module: instead of training a
classifier to mimic which variety farmers historically chose (which
variety_classifier.py shows isn't predictable from location/soil/nursery/
farm size at all -- every classifier lands within ~1pp of the majority-class
baseline), this reuses the already-trained yield predictor to simulate the
expected outcome of each variety choice for a given farmer profile and
recommends whichever variety maximizes predicted yield.

This is a behavior-mimicking-vs-outcome-optimizing distinction: the paper's
classifier answers "what do farmers like you usually plant?" (which, per
variety_classifier.py, has no real signal here); this answers "which variety
would be expected to yield the most for your specific field?" -- a more
directly useful question, and one the existing quantile regression model
already lets us answer without training anything new.

Run from the repo root:
    backend/.venv/bin/python analysis/variety_recommender.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app import predictor  # noqa: E402

GROUP_STATS_PATH = REPO_ROOT / "backend" / "app" / "data" / "group_stats.json"


def recommend_variety(agriblock: str, soil_type: str, nursery: str, hectares: float) -> pd.DataFrame:
    rows = []
    for variety in predictor.PREDICTOR_OPTIONS["variety"]:
        pred = predictor.predict_yield_per_ha(agriblock, variety, hectares, soil_type, nursery)
        rows.append({"variety": variety, **pred})
    df = pd.DataFrame(rows).sort_values("p50", ascending=False).reset_index(drop=True)
    return df


def describe_recommendation(df: pd.DataFrame) -> str:
    best, worst = df.iloc[0], df.iloc[-1]
    gap = best["p50"] - worst["p50"]
    # A gap smaller than the model's own p10-p90 spread for the top variety
    # is within the model's uncertainty band -- not a real distinction.
    noise_floor = best["p90"] - best["p10"]
    if gap < 0.1 * noise_floor:
        return (
            f"No meaningful difference detected among varieties for this profile "
            f"(best-worst gap of {gap:.0f} kg/ha is small relative to the model's own "
            f"prediction spread of {noise_floor:.0f} kg/ha). Any of {', '.join(df['variety'])} "
            f"would be expected to perform similarly here."
        )
    return f"Recommendation: {best['variety']} (predicted median {best['p50']:.0f} kg/ha, {gap:.0f} kg/ha ahead of the worst option)"


def all_location_profiles() -> list[dict]:
    # group_stats.json's 72 groups are keyed by (Agriblock, Variety, Soil Type,
    # Nursery) -- but Variety is exactly the dimension this recommender varies,
    # so iterating all 72 would re-test the same (Agriblock, Soil Type, Nursery)
    # combo up to 3x redundantly. Dedupe down to the true 6x2x2 = 24 distinct
    # location/soil/nursery profiles.
    groups = json.loads(GROUP_STATS_PATH.read_text())["groups"]
    seen = {}
    for g in groups:
        key = (g["agriblock"], g["soil_type"], g["nursery"])
        seen[key] = dict(agriblock=g["agriblock"], soil_type=g["soil_type"], nursery=g["nursery"], hectares=2)
    return list(seen.values())


def main() -> None:
    profiles = all_location_profiles()
    print(f"Testing all {len(profiles)} distinct (Agriblock, Soil Type, Nursery) profiles at 2 ha:\n")

    no_diff = 0
    for profile in profiles:
        df = recommend_variety(**profile)
        verdict = describe_recommendation(df)
        if verdict.startswith("No meaningful difference"):
            no_diff += 1

    print(f"{no_diff}/{len(profiles)} profiles show no meaningful difference among varieties.\n")

    print("--- Example detail ---")
    example = profiles[0]
    print(f"Profile: {example}")
    df = recommend_variety(**example)
    print(df.to_string(index=False))
    print(describe_recommendation(df))


if __name__ == "__main__":
    main()
