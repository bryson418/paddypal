import json
from pathlib import Path

import joblib
import pandas as pd

MODEL_PATH = Path(__file__).resolve().parent / "data" / "predictor_model.joblib"
META_PATH = Path(__file__).resolve().parent / "data" / "predictor_meta.json"

_models = joblib.load(MODEL_PATH)
META: dict = json.loads(META_PATH.read_text())

PREDICTOR_OPTIONS: dict = META["options"]
CV_METRICS: dict = META["cv_metrics"]
HECTARES_RANGE = META["hectares_range"]

_QUANTILE_KEYS = {0.10: "p10", 0.25: "p25", 0.50: "p50", 0.75: "p75", 0.90: "p90"}


def predict_yield_per_ha(
    agriblock: str, variety: str, hectares: float, soil_type: str, nursery: str
) -> dict:
    row = pd.DataFrame([{
        "Hectares": hectares, "Variety": variety, "Agriblock": agriblock,
        "Soil Types": soil_type, "Nursery": nursery,
    }])
    out = {}
    for q, key in _QUANTILE_KEYS.items():
        out[key] = round(float(_models[q].predict(row)[0]), 1)
    # Quantile models are fit independently and can cross on sparse/edge inputs;
    # enforce monotonicity so p10 <= p25 <= p50 <= p75 <= p90 always holds.
    ordered = ["p10", "p25", "p50", "p75", "p90"]
    for prev, cur in zip(ordered, ordered[1:]):
        if out[cur] < out[prev]:
            out[cur] = out[prev]
    return out
