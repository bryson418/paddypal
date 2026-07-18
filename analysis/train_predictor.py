"""Train quantile-regression models that predict yield-per-hectare from the
five pre-season-knowable features surfaced by replicating the wrapper FS
ensemble (Backward Elimination, RF-based stepwise selection, RF
SelectFromModel, RFE, Gradient Boosting importance -- unioned) from
Muthukumaran et al. (2023) -- see analysis/feature_selection.py -- adapted
to this continuous yield target and restricted to attributes a farmer can
actually supply before planting (excluding day-window weather readings and
post-harvest straw counts, which aren't known that far ahead).

Cross-validation shows Soil Types and Nursery move median R^2 by only ~0.2
percentage points over the 3-feature (Hectares, Variety, Agriblock) model,
within noise -- they're kept anyway since they were selected by the
replicated FS process and cost nothing at inference time.

Run from the repo root:
    backend/.venv/bin/python analysis/train_predictor.py
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "paddydataset.csv"
MODEL_PATH = REPO_ROOT / "backend" / "app" / "data" / "predictor_model.joblib"
META_PATH = REPO_ROOT / "backend" / "app" / "data" / "predictor_meta.json"

FEATURES = ["Hectares", "Variety", "Agriblock", "Soil Types", "Nursery"]
CAT_FEATURES = ["Variety", "Agriblock", "Soil Types", "Nursery"]
QUANTILES = [0.10, 0.25, 0.50, 0.75, 0.90]

# Same (Agriblock, Variety, Soil Types, Nursery) grouping used as the 72
# benchmark groups in train_model.py. Used here as the CV split key so that
# every row from a given combo lands in the same fold -- rows within a combo
# have tightly clustered yields (see group_stats.json), so a plain shuffled
# KFold would let the model partly memorize a combo's typical yield instead
# of generalizing to combos unseen at train time.
GROUP_COLS = ["Agriblock", "Variety", "Soil Types", "Nursery"]


def build_pipeline(quantile: float) -> Pipeline:
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CAT_FEATURES)], remainder="passthrough")
    gb = GradientBoostingRegressor(loss="quantile", alpha=quantile, n_estimators=150, max_depth=2, random_state=0)
    return Pipeline([("pre", pre), ("gb", gb)])


def cross_validate(df: pd.DataFrame, y: np.ndarray) -> dict:
    groups = df[GROUP_COLS].astype(str).agg("|".join, axis=1)
    gkf = GroupKFold(n_splits=5, shuffle=True, random_state=0)
    coverage80, coverage50, r2s = [], [], []
    for train_idx, test_idx in gkf.split(df, groups=groups):
        Xtr, Xte = df.iloc[train_idx], df.iloc[test_idx]
        ytr, yte = y[train_idx], y[test_idx]
        preds = {}
        for q in QUANTILES:
            model = build_pipeline(q)
            model.fit(Xtr, ytr)
            preds[q] = model.predict(Xte)
        in80 = (yte >= preds[0.10]) & (yte <= preds[0.90])
        in50 = (yte >= preds[0.25]) & (yte <= preds[0.75])
        coverage80.append(in80.mean())
        coverage50.append(in50.mean())
        ss_res = np.sum((yte - preds[0.50]) ** 2)
        ss_tot = np.sum((yte - yte.mean()) ** 2)
        r2s.append(1 - ss_res / ss_tot)
    return {
        "median_r2": round(float(np.mean(r2s)), 4),
        "coverage_80pct_interval": round(float(np.mean(coverage80)), 4),
        "coverage_50pct_interval": round(float(np.mean(coverage50)), 4),
    }


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    df = df.rename(columns={"Hectares ": "Hectares"})
    df["yield_per_ha"] = df["Paddy yield(in Kg)"] / df["Hectares"]

    X = df[FEATURES]
    y = df["yield_per_ha"].values

    cv_metrics = cross_validate(X, y)
    print("Cross-validated metrics:", json.dumps(cv_metrics, indent=2))

    models = {}
    for q in QUANTILES:
        model = build_pipeline(q)
        model.fit(X, y)
        models[q] = model

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(models, MODEL_PATH)

    meta = {
        "features": FEATURES,
        "categorical_features": CAT_FEATURES,
        "quantiles": QUANTILES,
        "options": {
            "agriblock": sorted(df["Agriblock"].unique().tolist()),
            "variety": sorted(df["Variety"].unique().tolist()),
            "soil_type": sorted(df["Soil Types"].unique().tolist()),
            "nursery": sorted(df["Nursery"].unique().tolist()),
        },
        "hectares_range": [float(df["Hectares"].min()), float(df["Hectares"].max())],
        "cv_metrics": cv_metrics,
        "feature_selection_note": (
            "Features chosen by replicating the wrapper FS ensemble (Backward "
            "Elimination, RF-based stepwise selection, RF SelectFromModel, RFE, "
            "Gradient Boosting importance -- unioned) from Muthukumaran et al. "
            "(2023) -- see analysis/feature_selection.py -- restricted to "
            "attributes known before the season starts. Soil Types and Nursery "
            "move median R^2 by only ~0.2 percentage points over Hectares+Variety"
            "+Agriblock alone, within noise."
        ),
    }
    META_PATH.write_text(json.dumps(meta, indent=2))
    print(f"Wrote model to {MODEL_PATH}")
    print(f"Wrote metadata to {META_PATH}")

    # Sanity check: predictions should reproduce the known size-tier step
    # (~5,750 kg/ha for 1-3 ha, ~6,100-6,200 kg/ha for 4-6 ha).
    print("\nSanity check -- median prediction by hectares (Kurinjipadi, ponmani, alluvial, dry):")
    for h in [1, 2, 3, 4, 5, 6]:
        row = pd.DataFrame([{
            "Hectares": h, "Variety": "ponmani", "Agriblock": "Kurinjipadi",
            "Soil Types": "alluvial", "Nursery": "dry",
        }])
        pred = models[0.50].predict(row)[0]
        print(f"  {h} ha -> {pred:.0f} kg/ha")


if __name__ == "__main__":
    main()
