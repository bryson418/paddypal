import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app import advice, data, predictor, season
from app.schemas import (
    AdviceRequest,
    AdviceResponse,
    Assessment,
    AssessmentRequest,
    AssessmentResponse,
    CheckInRequest,
    CheckInResponse,
    GroupInfo,
    OptionsResponse,
    PercentileBreakpoints,
    PredictionBreakpoints,
    PredictorOptionsResponse,
    PredictRequest,
    PredictResponse,
    SeasonPlanRequest,
    SeasonPlanResponse,
)

app = FastAPI(title="Paddy Yield Benchmark API")

# Comma-separated list of allowed origins, e.g. "https://your-app.vercel.app".
# Defaults to the local Vite dev server so nothing needs to be set to run
# locally; production deployments must set ALLOWED_ORIGINS explicitly.
_default_origins = "http://localhost:5173,http://127.0.0.1:5173"
_allowed_origins = [
    origin.strip()
    for origin in os.environ.get("ALLOWED_ORIGINS", _default_origins).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# (percentile, breakpoint key) pairs, low to high, used for interpolating an
# arbitrary yield value against a group's stored percentile breakpoints.
_CURVE = [(0, "min"), (10, "p10"), (25, "p25"), (50, "p50"), (75, "p75"), (90, "p90"), (100, "max")]


def interpolate_percentile_rank(value: float, breakpoints: dict) -> float:
    points = [(pct, breakpoints[key]) for pct, key in _CURVE]
    if value <= points[0][1]:
        return 0.0
    if value >= points[-1][1]:
        return 100.0
    for (pct_lo, val_lo), (pct_hi, val_hi) in zip(points, points[1:]):
        if val_lo <= value <= val_hi:
            if val_hi == val_lo:
                return float(pct_lo)
            frac = (value - val_lo) / (val_hi - val_lo)
            return round(pct_lo + frac * (pct_hi - pct_lo), 1)
    return 50.0


def verdict_for_rank(rank: float) -> str:
    if rank < 10:
        return "Well below typical — bottom 10% of farms with your profile"
    if rank < 25:
        return "Below typical"
    if rank < 75:
        return "In the typical range for farms with your profile"
    if rank < 90:
        return "Above typical"
    return "Well above typical — top 10% of farms with your profile"


def scale_breakpoints(breakpoints: dict, hectares: float) -> dict:
    return {k: round(v * hectares, 1) for k, v in breakpoints.items()}


@app.get("/api/options", response_model=OptionsResponse)
def get_options() -> OptionsResponse:
    return OptionsResponse(**data.OPTIONS)


@app.post("/api/assess", response_model=AssessmentResponse)
def assess(req: AssessmentRequest) -> AssessmentResponse:
    group = data.find_group(req.agriblock, req.variety, req.soil_type, req.nursery)
    if group is None:
        raise HTTPException(
            status_code=404,
            detail="No historical data for that combination of location, variety, soil type, and sowing method.",
        )

    yph = group["yield_per_ha"]
    total_kg = scale_breakpoints(yph, req.hectares)

    assessment = None
    if req.actual_yield_kg is not None:
        actual_yph = req.actual_yield_kg / req.hectares
        rank = interpolate_percentile_rank(actual_yph, yph)
        median_total = total_kg["p50"]
        top_q_total = total_kg["p75"]
        assessment = Assessment(
            yield_per_ha=round(actual_yph, 1),
            percentile_rank=rank,
            verdict=verdict_for_rank(rank),
            gap_to_median_kg=round(median_total - req.actual_yield_kg, 1),
            gap_to_median_pct=round((median_total - req.actual_yield_kg) / median_total * 100, 1),
            gap_to_top_quartile_kg=round(top_q_total - req.actual_yield_kg, 1),
            gap_to_top_quartile_pct=round((top_q_total - req.actual_yield_kg) / top_q_total * 100, 1),
        )

    return AssessmentResponse(
        group=GroupInfo(
            agriblock=group["agriblock"],
            variety=group["variety"],
            soil_type=group["soil_type"],
            nursery=group["nursery"],
            n=group["n"],
        ),
        expected_yield_per_ha=PercentileBreakpoints(**yph),
        expected_total_yield_kg=PercentileBreakpoints(**total_kg),
        weather=group["weather"],
        recipe=data.RECIPE,
        assessment=assessment,
    )


@app.get("/api/predict/options", response_model=PredictorOptionsResponse)
def get_predictor_options() -> PredictorOptionsResponse:
    return PredictorOptionsResponse(
        agriblock=predictor.PREDICTOR_OPTIONS["agriblock"],
        variety=predictor.PREDICTOR_OPTIONS["variety"],
        soil_type=predictor.PREDICTOR_OPTIONS["soil_type"],
        nursery=predictor.PREDICTOR_OPTIONS["nursery"],
        hectares_range=predictor.HECTARES_RANGE,
    )


@app.post("/api/predict", response_model=PredictResponse)
def predict(req: PredictRequest) -> PredictResponse:
    if req.agriblock not in predictor.PREDICTOR_OPTIONS["agriblock"]:
        raise HTTPException(status_code=422, detail="Unknown agriblock.")
    if req.variety not in predictor.PREDICTOR_OPTIONS["variety"]:
        raise HTTPException(status_code=422, detail="Unknown variety.")
    if req.soil_type not in predictor.PREDICTOR_OPTIONS["soil_type"]:
        raise HTTPException(status_code=422, detail="Unknown soil type.")
    if req.nursery not in predictor.PREDICTOR_OPTIONS["nursery"]:
        raise HTTPException(status_code=422, detail="Unknown nursery method.")

    yph = predictor.predict_yield_per_ha(
        req.agriblock, req.variety, req.hectares, req.soil_type, req.nursery
    )
    total_kg = scale_breakpoints(yph, req.hectares)

    return PredictResponse(
        predicted_yield_per_ha=PredictionBreakpoints(**yph),
        predicted_total_yield_kg=PredictionBreakpoints(**total_kg),
        model_r2=predictor.CV_METRICS["median_r2"],
        interval_coverage_80pct=predictor.CV_METRICS["coverage_80pct_interval"],
        note=(
            "This is a statistical association learned from historical records, not a "
            "guaranteed outcome or a causal claim -- about half of yield variation in this "
            "data is unexplained by location, variety, and farm size alone."
        ),
    )


@app.post("/api/advice", response_model=AdviceResponse)
def get_advice(req: AdviceRequest) -> AdviceResponse:
    if req.agriblock not in data.OPTIONS["agriblock"]:
        raise HTTPException(status_code=422, detail="Unknown agriblock.")
    if req.variety not in data.OPTIONS["variety"]:
        raise HTTPException(status_code=422, detail="Unknown variety.")
    if req.soil_type not in data.OPTIONS["soil_type"]:
        raise HTTPException(status_code=422, detail="Unknown soil type.")
    if req.nursery not in data.OPTIONS["nursery"]:
        raise HTTPException(status_code=422, detail="Unknown nursery method.")

    try:
        answer = advice.get_advice(
            req.agriblock, req.variety, req.soil_type, req.nursery, req.hectares, req.question
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    return AdviceResponse(answer=answer)


def _validate_profile(req) -> None:
    if req.agriblock not in data.OPTIONS["agriblock"]:
        raise HTTPException(status_code=422, detail="Unknown agriblock.")
    if req.variety not in data.OPTIONS["variety"]:
        raise HTTPException(status_code=422, detail="Unknown variety.")
    if req.soil_type not in data.OPTIONS["soil_type"]:
        raise HTTPException(status_code=422, detail="Unknown soil type.")
    if req.nursery not in data.OPTIONS["nursery"]:
        raise HTTPException(status_code=422, detail="Unknown nursery method.")


@app.post("/api/season/plan", response_model=SeasonPlanResponse)
def get_season_plan(req: SeasonPlanRequest) -> SeasonPlanResponse:
    _validate_profile(req)
    plan = season.build_plan(req.agriblock, req.variety, req.soil_type, req.nursery, req.hectares)
    return SeasonPlanResponse(**plan)


@app.post("/api/season/checkin", response_model=CheckInResponse)
def season_checkin(req: CheckInRequest) -> CheckInResponse:
    _validate_profile(req)
    result = season.check_in(
        req.agriblock, req.variety, req.soil_type, req.nursery, req.hectares, req.stage, req.observed
    )
    return CheckInResponse(**result)
