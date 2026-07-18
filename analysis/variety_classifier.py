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
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_validate
from sklearn.metrics import confusion_matrix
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

    # 5-fold stratified CV instead of a single 70/30 split -- a single split's
    # accuracy has no error bar and can shift with the random_state alone.
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    scorers = {"accuracy": "accuracy", "f1_macro": "f1_macro"}
    print(f"5-fold stratified CV, n={len(df)}, Classes: {dict(y.value_counts())}\n")

    rows = []
    for name, clf in CLASSIFIERS.items():
        pipe = build_pipeline(clf)
        cv_results = cross_validate(pipe, X, y, cv=cv, scoring=scorers)
        rows.append({
            "classifier": name,
            "accuracy": f"{cv_results['test_accuracy'].mean():.4f} +/- {cv_results['test_accuracy'].std():.4f}",
            "f1_macro": f"{cv_results['test_f1_macro'].mean():.4f} +/- {cv_results['test_f1_macro'].std():.4f}",
        })

        oof_pred = cross_val_predict(pipe, X, y, cv=cv)
        print(f"--- {name} --- out-of-fold confusion matrix (labels={sorted(y.unique())})")
        print(confusion_matrix(y, oof_pred, labels=sorted(y.unique())))

    results = pd.DataFrame(rows)
    print("\n=== 5-fold CV performance comparison (target: Variety, pre-planting features only) ===")
    print(results.to_string(index=False))
    majority = y.value_counts(normalize=True).max()
    print(f"\nBaseline (always guess majority class '{y.mode()[0]}') accuracy: {round(majority, 4)}")


if __name__ == "__main__":
    main()
