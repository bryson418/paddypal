"""Formal statistical test of which factors actually affect yield.

Earlier analyses (feature_selection.py, train_predictor.py ablation,
variety_recommender.py) inferred factor importance indirectly, via ML
model behavior: feature-importance votes, R^2 change on removal, or gaps
between predicted quantiles. This runs a classical two-way ANCOVA --
OLS with categorical factors plus Hectares as a continuous covariate --
to get a direct F-statistic and p-value per factor, plus partial
eta-squared (share of variance each factor explains) as an effect size.

This is a genuine cross-check: if Agriblock and Variety come back
significant while Soil Types and Nursery don't, that independently
confirms (via a completely different statistical method) what the
ablation-based R^2 comparisons in train_predictor.py already suggested.

Run from the repo root:
    backend/.venv/bin/python analysis/anova_test.py
"""
import json
from pathlib import Path

import pandas as pd
import statsmodels.api as sm
from statsmodels.formula.api import ols

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "paddydataset.csv"
OUT_PATH = REPO_ROOT / "backend" / "app" / "data" / "anova_result.json"


def partial_eta_squared(anova_table: pd.DataFrame) -> pd.Series:
    ss_residual = anova_table.loc["Residual", "sum_sq"]
    return anova_table["sum_sq"] / (anova_table["sum_sq"] + ss_residual)


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    df = df.rename(columns={"Hectares ": "Hectares", "Soil Types": "SoilTypes"})
    df["yield_per_ha"] = df["Paddy yield(in Kg)"] / df["Hectares"]

    model = ols(
        "yield_per_ha ~ Hectares + C(Agriblock) + C(Variety) + C(SoilTypes) + C(Nursery)",
        data=df,
    ).fit()

    anova_table = sm.stats.anova_lm(model, typ=2)
    anova_table["partial_eta_sq"] = partial_eta_squared(anova_table)
    anova_table["significant (p<0.05)"] = anova_table["PR(>F)"] < 0.05

    pd.set_option("display.width", 120)
    print(anova_table.round(5))

    print(f"\nOverall model R^2: {model.rsquared:.4f}")
    print("\nInterpretation (partial eta-squared = share of variance uniquely explained by that factor):")
    factors = []
    for factor in anova_table.index:
        if factor == "Residual":
            continue
        row = anova_table.loc[factor]
        significant = bool(row["PR(>F)"] < 0.05)
        verdict = "SIGNIFICANT" if significant else "not significant"
        print(f"  {factor}: p={row['PR(>F)']:.4g}, partial eta^2={row['partial_eta_sq']:.4f} -> {verdict}")
        factors.append({
            "factor": factor.replace("C(", "").replace(")", ""),
            # Not rounded: some p-values (e.g. Hectares') are ~1e-284 and would
            # collapse to 0.0 under fixed-decimal rounding.
            "p_value": float(row["PR(>F)"]),
            "partial_eta_sq": round(float(row["partial_eta_sq"]), 4),
            "significant": significant,
        })

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({
        "model": "yield_per_ha ~ Hectares + Agriblock + Variety + SoilTypes + Nursery",
        "overall_r2": round(float(model.rsquared), 4),
        "factors": factors,
        "note": (
            "Two-way ANCOVA (OLS with categorical factors + Hectares as a continuous "
            "covariate) on the full historical dataset. partial_eta_sq is each factor's "
            "unique share of variance explained; significant means p<0.05."
        ),
    }, indent=2))
    print(f"\nWrote {OUT_PATH}")


if __name__ == "__main__":
    main()
