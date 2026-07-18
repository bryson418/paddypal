"""Mirrors the paper's Seed Selection Module literally -- DT/RF/KNN/SVM/NB
predicting Paddy Variety -- but restricted to features a farmer actually has
*before* choosing a variety (Agriblock, Soil Types, Nursery, Hectares).
Unlike the paper, this excludes weather and yield: those aren't known yet
when variety is being chosen, so including them would leak information from
after the decision point.

This is a sanity check before building variety_recommender.py's
outcome-based recommendation: if variety isn't predictable from these
factors at all (i.e. no better than majority-class baseline), that tells us
farmers' historical variety choices aren't driven by location/soil/nursery/
farm size -- which is exactly what the crosstab in variety_recommender.py's
docstring suggests (variety proportions are similar across every
Agriblock x Soil Types x Nursery combination).

Run from the repo root:
    backend/.venv/bin/python analysis/variety_classifier.py
"""
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "paddydataset.csv"

TARGET = "Variety"
NUMERIC_FEATURES = ["Hectares"]
CATEGORICAL_FEATURES = ["Agriblock", "Soil Types", "Nursery"]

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
            "f1_macro": round(f1_score(yte, pred, average="macro"), 4),
        })
        print(f"--- {name} --- confusion matrix (labels={sorted(y.unique())})")
        print(confusion_matrix(yte, pred, labels=sorted(y.unique())))

    results = pd.DataFrame(rows).sort_values("accuracy", ascending=False)
    print("\n=== Performance comparison (target: Variety, pre-planting features only) ===")
    print(results.to_string(index=False))
    majority = y.value_counts(normalize=True).max()
    print(f"\nBaseline (always guess majority class '{y.mode()[0]}') accuracy: {round(majority, 4)}")


if __name__ == "__main__":
    main()
