from typing import Optional

from pydantic import BaseModel, Field


class OptionsResponse(BaseModel):
    agriblock: list[str]
    variety: list[str]
    soil_type: list[str]
    nursery: list[str]


class AssessmentRequest(BaseModel):
    agriblock: str
    variety: str
    soil_type: str
    nursery: str
    hectares: float = Field(gt=0, le=50)
    # Upper bound is a generous sanity ceiling (well above any real paddy yield,
    # even at max hectares) meant to catch data-entry typos, not real outliers.
    actual_yield_kg: Optional[float] = Field(default=None, gt=0, le=500_000)


class PercentileBreakpoints(BaseModel):
    p10: float
    p25: float
    p50: float
    p75: float
    p90: float
    min: float
    max: float


class GroupInfo(BaseModel):
    agriblock: str
    variety: str
    soil_type: str
    nursery: str
    n: int


class Assessment(BaseModel):
    yield_per_ha: float
    percentile_rank: float
    verdict: str
    gap_to_median_kg: float
    gap_to_median_pct: float
    gap_to_top_quartile_kg: float
    gap_to_top_quartile_pct: float


class AssessmentResponse(BaseModel):
    group: GroupInfo
    expected_yield_per_ha: PercentileBreakpoints
    expected_total_yield_kg: PercentileBreakpoints
    weather: dict[str, float]
    recipe: dict[str, float]
    assessment: Optional[Assessment] = None


class PredictorOptionsResponse(BaseModel):
    agriblock: list[str]
    variety: list[str]
    soil_type: list[str]
    nursery: list[str]
    hectares_range: list[float]


class PredictRequest(BaseModel):
    agriblock: str
    variety: str
    soil_type: str
    nursery: str
    hectares: float = Field(gt=0, le=50)


class PredictionBreakpoints(BaseModel):
    p10: float
    p25: float
    p50: float
    p75: float
    p90: float


class PredictResponse(BaseModel):
    predicted_yield_per_ha: PredictionBreakpoints
    predicted_total_yield_kg: PredictionBreakpoints
    model_r2: float
    interval_coverage_80pct: float
    note: str


class AdviceRequest(BaseModel):
    agriblock: str
    variety: str
    soil_type: str
    nursery: str
    hectares: float = Field(gt=0, le=50)
    question: str = Field(min_length=1, max_length=1000)


class AdviceResponse(BaseModel):
    answer: str


class SeasonPlanRequest(BaseModel):
    agriblock: str
    variety: str
    soil_type: str
    nursery: str
    hectares: float = Field(gt=0, le=50)


class ScheduleItem(BaseModel):
    day: int
    label: str
    amount: float
    unit: str


class StageVariable(BaseModel):
    column: str
    label: str
    days: str
    historical_mean: Optional[float] = None


class SeasonStage(BaseModel):
    stage: int
    name: str
    variables: list[StageVariable]


class SeasonPlanResponse(BaseModel):
    schedule: list[ScheduleItem]
    stages: list[SeasonStage]
    group_n: Optional[int] = None


class CheckInRequest(BaseModel):
    agriblock: str
    variety: str
    soil_type: str
    nursery: str
    hectares: float = Field(gt=0, le=50)
    stage: int = Field(ge=0, le=3)
    observed: dict[str, float]


class CheckInVariable(BaseModel):
    column: str
    label: str
    days: str
    observed: float
    historical_mean: Optional[float] = None
    gap: Optional[float] = None
    actionable: bool
    suggested_water_mm: Optional[float] = None
    suggested_water_liters: Optional[float] = None
    advice: str


class CheckInResponse(BaseModel):
    stage: int
    variables: list[CheckInVariable]
