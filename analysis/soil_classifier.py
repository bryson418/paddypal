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
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_validate
from sklearn.metrics import confusion_matrix, f1_score, make_scorer, precision_score, recall_score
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

    # 5-fold stratified CV instead of a single 70/30 split: a single split's
    # accuracy has no error bar and can shift with the random_state alone.
    # Reporting mean +/- std across folds is the honest version of this
    # comparison, consistent with how the yield predictor is validated.
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    scorers = {
        "accuracy": "accuracy",
        "precision": make_scorer(precision_score, pos_label="clay"),
        "recall": make_scorer(recall_score, pos_label="clay"),
        "f1": make_scorer(f1_score, pos_label="clay"),
    }
    print(f"5-fold stratified CV, n={len(df)}, Classes: {dict(y.value_counts())}\n")

    rows = []
    for name, clf in CLASSIFIERS.items():
        pipe = build_pipeline(clf)
        cv_results = cross_validate(pipe, X, y, cv=cv, scoring=scorers)
        rows.append({
            "classifier": name,
            "accuracy": f"{cv_results['test_accuracy'].mean():.4f} +/- {cv_results['test_accuracy'].std():.4f}",
            "precision": f"{cv_results['test_precision'].mean():.4f} +/- {cv_results['test_precision'].std():.4f}",
            "recall": f"{cv_results['test_recall'].mean():.4f} +/- {cv_results['test_recall'].std():.4f}",
            "f1": f"{cv_results['test_f1'].mean():.4f} +/- {cv_results['test_f1'].std():.4f}",
        })

        # Out-of-fold predictions across the whole dataset give a more stable
        # confusion matrix than any single fold would.
        oof_pred = cross_val_predict(pipe, X, y, cv=cv)
        cm = confusion_matrix(y, oof_pred, labels=sorted(y.unique()))
        print(f"--- {name} --- out-of-fold confusion matrix (rows=true, cols=pred, labels={sorted(y.unique())})")
        print(cm)

    results = pd.DataFrame(rows)
    print("\n=== 5-fold CV performance comparison (target: Soil Types), mean +/- std across folds ===")
    print(results.to_string(index=False))
    print(
        "\nBaseline (majority-class guess 'clay' every time) accuracy: "
        f"{round((y == 'clay').mean(), 4)}"
    )


if __name__ == "__main__":
    main()
