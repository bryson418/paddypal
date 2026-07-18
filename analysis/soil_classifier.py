"""Classifier comparison mirroring the paper's Seed Selection Module (DT, RF,
KNN, SVM, NB compared via accuracy/precision/recall/F1 -- their Table 4), but
with Soil Types as the target instead of Paddy Variety.

Unlike variety (a real farmer decision) or yield (a genuinely unknown future
outcome), soil type is directly observable by the farmer without a model --
so this is a methodology exercise (can these other factors predict soil type
well?), not a live recommendation feature. See the module docstring in
feature_selection.py for the related FS-replication work.

Run from the repo root:
    backend/.venv/bin/python analysis/soil_classifier.py
"""
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score, recall_score,
)
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "paddydataset.csv"

TARGET = "Soil Types"

# Same exclusion as feature_selection.py: these are exact per-hectare
# multiples of Hectares and add no information beyond it.
REDUNDANT_WITH_HECTARES = [
    "Seedrate(in Kg)", "LP_Mainfield(in Tonnes)", "Nursery area (Cents)",
    "LP_nurseryarea(in Tonnes)", "DAP_20days", "Weed28D_thiobencarb",
    "Urea_40Days", "Potassh_50Days", "Micronutrients_70Days", "Pest_60Day(in ml)",
]

NUMERIC_FEATURES = [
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
    "Trash(in bundles)", "yield_per_ha",
]

CATEGORICAL_FEATURES = [
    "Agriblock", "Variety", "Nursery",
    "Wind Direction_D1_D30", "Wind Direction_D31_D60",
    "Wind Direction_D61_D90", "Wind Direction_D91_D120",
]

CLASSIFIERS = {
    "DT": DecisionTreeClassifier(random_state=0, max_depth=7, min_samples_leaf=20),
    "RF": RandomForestClassifier(random_state=0, n_estimators=100),
    "KNN": KNeighborsClassifier(n_neighbors=5),
    "SVM": SVC(kernel="linear", random_state=0),
    "NB": GaussianNB(),
}


def build_pipeline(clf) -> Pipeline:
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ("num", StandardScaler(), NUMERIC_FEATURES),
    ])
    return Pipeline([("pre", pre), ("clf", clf)])


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    df = df.rename(columns={"Hectares ": "Hectares"})
    df["yield_per_ha"] = df["Paddy yield(in Kg)"] / df["Hectares"]

    X = df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    y = df[TARGET]

    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
    print(f"Train: {len(Xtr)}  Test: {len(Xte)}  Classes: {dict(y.value_counts())}\n")

    rows = []
    for name, clf in CLASSIFIERS.items():
        pipe = build_pipeline(clf)
        pipe.fit(Xtr, ytr)
        pred = pipe.predict(Xte)
        rows.append({
            "classifier": name,
            "accuracy": round(accuracy_score(yte, pred), 4),
            "precision": round(precision_score(yte, pred, pos_label="clay"), 4),
            "recall": round(recall_score(yte, pred, pos_label="clay"), 4),
            "f1": round(f1_score(yte, pred, pos_label="clay"), 4),
        })
        cm = confusion_matrix(yte, pred, labels=sorted(y.unique()))
        print(f"--- {name} --- confusion matrix (rows=true, cols=pred, labels={sorted(y.unique())})")
        print(cm)

    results = pd.DataFrame(rows).sort_values("accuracy", ascending=False)
    print("\n=== Performance comparison (target: Soil Types) ===")
    print(results.to_string(index=False))
    print(
        "\nBaseline (majority-class guess 'clay' every time) accuracy: "
        f"{round((y == 'clay').mean(), 4)}"
    )


if __name__ == "__main__":
    main()
