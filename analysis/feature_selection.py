"""Replicates the wrapper feature-selection ensemble from Muthukumaran et al.
(2023), "A Hybrid Machine Learning Model with Combined Wrapper Feature
Selection Techniques to Improve the Yield of Paddy" (IJECE 10(12)), adapted
to our actual prediction target (yield-per-hectare, a continuous variable)
instead of the paper's target (paddy variety, a class label).

The paper runs five wrapper-style FS methods and unions their outputs:
  1. Backward Elimination      -- OLS regression, iteratively drop the
                                   feature with the highest p-value until
                                   all remaining are below SL=0.05.
  2. "Stepwise Forward Selection" -- as actually implemented in the paper
                                   (section 5.2): a Random Forest ranked by
                                   Gini/impurity importance, keep top-20.
  3. Feature Importance by RF   -- sklearn SelectFromModel wrapping a
                                   Random Forest, automatic importance
                                   threshold.
  4. Recursive Feature Elimination -- true sklearn RFE (the paper's own
                                   implementation of "RFE" was actually
                                   identical to method 3; we implement the
                                   real algorithm instead of duplicating it).
  5. Gradient Boosting importance -- GradientBoostingRegressor,
                                   friedman_mse-based importances, top-20.

Two data-driven adjustments made before running any of this (see
train_model.py's sanity check, extended here): ten columns are exact
per-hectare multiples of Hectares (Seedrate, LP_Mainfield, Nursery area,
LP_nurseryarea, DAP_20days, Weed28D_thiobencarb, Urea_40Days,
Potassh_50Days, Micronutrients_70Days, Pest_60Day) -- perfectly collinear
with Hectares, contributing zero information beyond farm size for ANY
target and making OLS singular if included. They are excluded from the
candidate pool; Hectares stands in for them.

Run from the repo root:
    backend/.venv/bin/python analysis/feature_selection.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.feature_selection import RFE, SelectFromModel

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "paddydataset.csv"
OUT_PATH = REPO_ROOT / "analysis" / "feature_selection_result.json"

# Exact per-hectare multiples of Hectares -- see docstring above.
REDUNDANT_WITH_HECTARES = [
    "Seedrate(in Kg)", "LP_Mainfield(in Tonnes)", "Nursery area (Cents)",
    "LP_nurseryarea(in Tonnes)", "DAP_20days", "Weed28D_thiobencarb",
    "Urea_40Days", "Potassh_50Days", "Micronutrients_70Days", "Pest_60Day(in ml)",
]

NUMERIC_CANDIDATES = [
    "Hectares",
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
    "Trash(in bundles)",
]

CATEGORICAL_CANDIDATES = [
    "Agriblock", "Variety", "Soil Types", "Nursery",
    "Wind Direction_D1_D30", "Wind Direction_D31_D60",
    "Wind Direction_D61_D90", "Wind Direction_D91_D120",
]

TOP_K = 20
SIGNIFICANCE_LEVEL = 0.05
RF_KWARGS = dict(n_estimators=100, random_state=0, n_jobs=1)
AGREEMENT_THRESHOLD = 3  # require this many of the 5 methods to agree, instead of a bare union


def build_design_matrix(df: pd.DataFrame) -> pd.DataFrame:
    # drop_first avoids the dummy-variable trap (every categorical's dummies
    # otherwise sum to exactly 1 per row, collinear with an added intercept).
    # Harmless for the tree-based methods below; required for
    # backward_elimination's OLS to be well-conditioned.
    X = pd.get_dummies(df[CATEGORICAL_CANDIDATES], prefix_sep="=", drop_first=True)
    for col in NUMERIC_CANDIDATES:
        X[col] = df[col].astype(float)
    return X


def raw_name(encoded_col: str) -> str:
    return encoded_col.split("=")[0] if "=" in encoded_col else encoded_col


def to_raw_feature_set(selected_cols) -> set:
    return {raw_name(c) for c in selected_cols}


# All 20 weather numeric columns and all 4 wind-direction categoricals take
# only 6 distinct values in the entire dataset -- one fixed reading per
# Agriblock, not per farm or season (verified: grouping any of them by
# Agriblock gives nunique()==1 within every block, and the full weather
# block has exactly 6 distinct rows total, matching the 6 Agriblocks). They
# are therefore an exact re-encoding of the 6-level Agriblock category and
# add no information beyond it -- the same relationship as the
# REDUNDANT_WITH_HECTARES columns above, just discovered empirically rather
# than by construction. Combined with pd.get_dummies() encoding every level
# of every categorical (no dropped reference level, so each categorical's
# dummies sum to exactly 1 per row -- collinear with the intercept added by
# sm.add_constant()), this makes backward_elimination's OLS design matrix
# severely rank-deficient whenever Agriblock and any of these columns are
# both included (condition number ~1e18, rank 12 of 62 columns). The other
# four methods below aren't affected, since none of them invert a matrix --
# they just split importance across collinear features. Only
# backward_elimination needs a reduced, well-conditioned design matrix.
AGRIBLOCK_DETERMINED = [c for c in NUMERIC_CANDIDATES if c != "Hectares"] + [
    "Wind Direction_D1_D30", "Wind Direction_D31_D60",
    "Wind Direction_D61_D90", "Wind Direction_D91_D120",
]


def build_ols_design_matrix(X: pd.DataFrame) -> pd.DataFrame:
    drop_cols = [c for c in X.columns if raw_name(c) in AGRIBLOCK_DETERMINED]
    return X.drop(columns=drop_cols)


def backward_elimination(X: pd.DataFrame, y: np.ndarray) -> list:
    cols = list(X.columns)
    Xw = X.copy()
    while True:
        Xc = sm.add_constant(Xw.astype(float))
        model = sm.OLS(y, Xc).fit()
        pvals = model.pvalues.drop("const")
        worst_col, worst_p = pvals.idxmax(), pvals.max()
        if worst_p <= SIGNIFICANCE_LEVEL or len(cols) <= 1:
            break
        cols.remove(worst_col)
        Xw = Xw[cols]
    return cols


def rf_top_k(X: pd.DataFrame, y: np.ndarray, k: int) -> list:
    rf = RandomForestRegressor(**RF_KWARGS)
    rf.fit(X, y)
    ranked = pd.Series(rf.feature_importances_, index=X.columns).sort_values(ascending=False)
    return ranked.head(k).index.tolist()


def rf_select_from_model(X: pd.DataFrame, y: np.ndarray) -> list:
    rf = RandomForestRegressor(**RF_KWARGS)
    selector = SelectFromModel(rf, threshold="median")
    selector.fit(X, y)
    return X.columns[selector.get_support()].tolist()


def recursive_feature_elimination(X: pd.DataFrame, y: np.ndarray, k: int) -> list:
    rf = RandomForestRegressor(**RF_KWARGS)
    rfe = RFE(rf, n_features_to_select=k, step=1)
    rfe.fit(X, y)
    return X.columns[rfe.get_support()].tolist()


def gb_top_k(X: pd.DataFrame, y: np.ndarray, k: int) -> list:
    gb = GradientBoostingRegressor(random_state=0)
    gb.fit(X, y)
    ranked = pd.Series(gb.feature_importances_, index=X.columns).sort_values(ascending=False)
    return ranked.head(k).index.tolist()


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    df = df.rename(columns={"Hectares ": "Hectares"})
    df["yield_per_ha"] = df["Paddy yield(in Kg)"] / df["Hectares"]
    y = df["yield_per_ha"].values

    X = build_design_matrix(df)
    X_ols = build_ols_design_matrix(X)

    print(f"Candidate encoded columns: {X.shape[1]} "
          f"(from {len(NUMERIC_CANDIDATES)} numeric + {len(CATEGORICAL_CANDIDATES)} categorical raw attributes)")
    print(f"Excluded as redundant with Hectares: {REDUNDANT_WITH_HECTARES}")
    print(f"Backward elimination candidate columns: {X_ols.shape[1]} "
          f"(additionally excludes columns redundant with Agriblock: {AGRIBLOCK_DETERMINED})\n")

    results = {}
    results["backward_elimination"] = backward_elimination(X_ols, y)
    results["stepwise_forward_selection_rf"] = rf_top_k(X, y, TOP_K)
    results["feature_importance_rf"] = rf_select_from_model(X, y)
    results["recursive_feature_elimination"] = recursive_feature_elimination(X, y, TOP_K)
    results["gradient_boosting"] = gb_top_k(X, y, TOP_K)

    raw_sets = {name: to_raw_feature_set(cols) for name, cols in results.items()}

    for name, cols in results.items():
        print(f"--- {name} ({len(cols)} encoded columns -> {len(raw_sets[name])} raw attributes) ---")
        print(sorted(raw_sets[name]))
        print()

    union_raw = set().union(*raw_sets.values())
    print(f"=== Union across all 5 methods (Poincare/inclusion-exclusion): "
          f"{len(union_raw)} raw attributes ===")
    print(sorted(union_raw))

    vote_counts = {}
    for feat in union_raw:
        vote_counts[feat] = sum(feat in s for s in raw_sets.values())
    print("\nVote count per attribute (out of 5 methods):")
    for feat, n in sorted(vote_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {n}/5  {feat}")

    agreed = sorted(f for f, n in vote_counts.items() if n >= AGREEMENT_THRESHOLD)
    print(f"\n=== Features with >= {AGREEMENT_THRESHOLD}/5 method agreement: "
          f"{len(agreed)} raw attributes ===")
    print(agreed)

    OUT_PATH.write_text(json.dumps({
        "per_method_encoded": results,
        "per_method_raw": {k: sorted(v) for k, v in raw_sets.items()},
        "union_raw": sorted(union_raw),
        "vote_counts": vote_counts,
        "agreement_threshold": AGREEMENT_THRESHOLD,
        "features_at_threshold": agreed,
    }, indent=2))
    print(f"\nWrote {OUT_PATH}")


if __name__ == "__main__":
    main()
