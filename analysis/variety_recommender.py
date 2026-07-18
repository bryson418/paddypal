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
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app import predictor  # noqa: E402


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


def main() -> None:
    examples = [
        dict(agriblock="Kurinjipadi", soil_type="alluvial", nursery="dry", hectares=2),
        dict(agriblock="Panruti", soil_type="clay", nursery="wet", hectares=4),
    ]
    for profile in examples:
        print(f"--- Profile: {profile} ---")
        df = recommend_variety(**profile)
        print(df.to_string(index=False))
        print(describe_recommendation(df) + "\n")


if __name__ == "__main__":
    main()
