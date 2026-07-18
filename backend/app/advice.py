import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

from app import data, predictor

load_dotenv()

_api_key = os.environ.get("GEMINI_API_KEY")
_client = genai.Client(api_key=_api_key) if _api_key else None

MODEL = "gemini-flash-lite-latest"

ANOVA_PATH = Path(__file__).resolve().parent / "data" / "anova_result.json"
ANOVA: dict = json.loads(ANOVA_PATH.read_text())

SYSTEM_PROMPT = """You are an agronomy assistant for a paddy (rice) yield benchmarking tool used by \
farmers in the Cuddalore/Kallakurichi region of Tamil Nadu, India.

You will be given a farmer's field profile along with historical benchmark data for farms that \
share that same profile (location, variety, soil type, sowing method), plus the results of the \
statistical feature-selection work behind this tool's yield predictor. Ground every claim in the \
numbers you're given -- don't invent numbers, and be explicit that these are statistical \
associations in historical data, not causal claims or guarantees.

When the farmer asks which factors to focus on, prioritize levers they actually control (variety \
choice, soil/sowing method where flexible, adherence to the standard input schedule) over things \
they don't (past weather). Use the ANCOVA p-values and effect sizes you're given to decide which \
factors actually matter -- don't rely on general farming knowledge for that judgment, and don't \
state a specific number (a percentage, an R^2 contribution, etc.) unless it's one of the numbers \
you were actually given in this prompt.

Answer the farmer's question directly, in the first sentence. Don't open with a restatement of \
their situation or a "based on historical data" preamble -- lead with the answer.

Keep responses concise -- a few short paragraphs or a short list, not an essay."""


def _build_context(agriblock: str, variety: str, soil_type: str, nursery: str, hectares: float) -> str:
    group = data.find_group(agriblock, variety, soil_type, nursery)
    lines = [
        f"Farmer profile: Agriblock={agriblock}, Variety={variety}, Soil Type={soil_type}, "
        f"Nursery={nursery}, Farm size={hectares} ha",
    ]
    if group:
        yph = group["yield_per_ha"]
        lines.append(
            f"Historical peers with this exact profile: n={group['n']} farms. "
            f"Yield per hectare (kg/ha) -- p10={yph['p10']}, p25={yph['p25']}, median={yph['p50']}, "
            f"p75={yph['p75']}, p90={yph['p90']} (min={yph['min']}, max={yph['max']})."
        )
        lines.append(f"Average historical weather for this group: {group['weather']}")
    else:
        lines.append("No historical peer group found for this exact combination.")

    lines.append(f"Fixed per-hectare input recipe used across all farms in the dataset: {data.RECIPE}")
    lines.append(
        "Pre-season yield predictor (gradient-boosted quantile regression, cross-validated) uses "
        f"features {predictor.META['features']}, median R^2={predictor.CV_METRICS['median_r2']}, "
        f"80% interval coverage={predictor.CV_METRICS['coverage_80pct_interval']}. "
        f"{predictor.META.get('feature_selection_note', '')}"
    )
    anova_lines = ", ".join(
        f"{f['factor']} ({'significant' if f['significant'] else 'not significant'}, "
        f"p={f['p_value']:.3g}, partial eta^2={f['partial_eta_sq']})"
        for f in ANOVA["factors"]
    )
    lines.append(
        f"Statistical test of which factors actually affect yield ({ANOVA['model']}, "
        f"overall R^2={ANOVA['overall_r2']}): {anova_lines}."
    )
    return "\n".join(lines)


def get_advice(agriblock: str, variety: str, soil_type: str, nursery: str, hectares: float, question: str) -> str:
    if _client is None:
        raise RuntimeError(
            "The advice feature isn't configured yet -- GEMINI_API_KEY is missing. "
            "Get a free key at https://aistudio.google.com/apikey and add it to backend/.env."
        )

    context = _build_context(agriblock, variety, soil_type, nursery, hectares)
    try:
        response = _client.models.generate_content(
            model=MODEL,
            contents=f"{context}\n\nFarmer's question: {question}",
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=1024,
            ),
        )
    except APIError as exc:
        raise RuntimeError(f"The advice feature failed: {exc}") from exc

    return (response.text or "").strip()
