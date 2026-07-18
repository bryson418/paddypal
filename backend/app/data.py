import json
from pathlib import Path
from typing import Optional

DATA_PATH = Path(__file__).resolve().parent / "data" / "group_stats.json"
_stats = json.loads(DATA_PATH.read_text())

OPTIONS: dict = _stats["options"]
RECIPE: dict = _stats["recipe"]
GLOBAL_YIELD_PER_HA: dict = _stats["global_yield_per_ha"]

_GROUPS_BY_KEY = {
    (g["agriblock"], g["variety"], g["soil_type"], g["nursery"]): g
    for g in _stats["groups"]
}


def find_group(agriblock: str, variety: str, soil_type: str, nursery: str) -> Optional[dict]:
    return _GROUPS_BY_KEY.get((agriblock, variety, soil_type, nursery))
