const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

export interface Options {
  agriblock: string[];
  variety: string[];
  soil_type: string[];
  nursery: string[];
}

export interface AssessRequest {
  agriblock: string;
  variety: string;
  soil_type: string;
  nursery: string;
  hectares: number;
  actual_yield_kg?: number;
}

export interface Breakpoints {
  p10: number;
  p25: number;
  p50: number;
  p75: number;
  p90: number;
  min: number;
  max: number;
}

export interface Assessment {
  yield_per_ha: number;
  percentile_rank: number;
  verdict: string;
  gap_to_median_kg: number;
  gap_to_median_pct: number;
  gap_to_top_quartile_kg: number;
  gap_to_top_quartile_pct: number;
}

export interface AssessResponse {
  group: {
    agriblock: string;
    variety: string;
    soil_type: string;
    nursery: string;
    n: number;
  };
  expected_yield_per_ha: Breakpoints;
  expected_total_yield_kg: Breakpoints;
  weather: Record<string, number>;
  recipe: Record<string, number>;
  assessment: Assessment | null;
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = typeof body.detail === "string"
      ? body.detail
      : Array.isArray(body.detail)
        ? "Please double-check the values you entered."
        : `Request failed (${res.status})`;
    throw new Error(detail);
  }
  return res.json();
}

export function fetchOptions(): Promise<Options> {
  return fetch(`${API_BASE}/api/options`).then((r) => handle<Options>(r));
}

export function assess(req: AssessRequest): Promise<AssessResponse> {
  return fetch(`${API_BASE}/api/assess`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  }).then((r) => handle<AssessResponse>(r));
}

export interface PredictorOptions {
  agriblock: string[];
  variety: string[];
  soil_type: string[];
  nursery: string[];
  hectares_range: [number, number];
}

export interface PredictRequest {
  agriblock: string;
  variety: string;
  soil_type: string;
  nursery: string;
  hectares: number;
}

export interface PredictionBreakpoints {
  p10: number;
  p25: number;
  p50: number;
  p75: number;
  p90: number;
}

export interface PredictResponse {
  predicted_yield_per_ha: PredictionBreakpoints;
  predicted_total_yield_kg: PredictionBreakpoints;
  model_r2: number;
  interval_coverage_80pct: number;
  note: string;
}

export function fetchPredictorOptions(): Promise<PredictorOptions> {
  return fetch(`${API_BASE}/api/predict/options`).then((r) => handle<PredictorOptions>(r));
}

export function predict(req: PredictRequest): Promise<PredictResponse> {
  return fetch(`${API_BASE}/api/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  }).then((r) => handle<PredictResponse>(r));
}

export interface AdviceRequest {
  agriblock: string;
  variety: string;
  soil_type: string;
  nursery: string;
  hectares: number;
  question: string;
}

export interface AdviceResponse {
  answer: string;
}

export function getAdvice(req: AdviceRequest): Promise<AdviceResponse> {
  return fetch(`${API_BASE}/api/advice`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  }).then((r) => handle<AdviceResponse>(r));
}

export interface SeasonPlanRequest {
  agriblock: string;
  variety: string;
  soil_type: string;
  nursery: string;
  hectares: number;
}

export interface ScheduleItem {
  day: number;
  label: string;
  amount: number;
  unit: string;
}

export interface StageVariable {
  column: string;
  label: string;
  days: string;
  historical_mean: number | null;
}

export interface SeasonStage {
  stage: number;
  name: string;
  variables: StageVariable[];
}

export interface SeasonPlanResponse {
  schedule: ScheduleItem[];
  stages: SeasonStage[];
  group_n: number | null;
}

export function getSeasonPlan(req: SeasonPlanRequest): Promise<SeasonPlanResponse> {
  return fetch(`${API_BASE}/api/season/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  }).then((r) => handle<SeasonPlanResponse>(r));
}

export interface CheckInRequest {
  agriblock: string;
  variety: string;
  soil_type: string;
  nursery: string;
  hectares: number;
  stage: number;
  observed: Record<string, number>;
}

export interface CheckInVariable {
  column: string;
  label: string;
  days: string;
  observed: number;
  historical_mean: number | null;
  gap: number | null;
  actionable: boolean;
  suggested_water_mm: number | null;
  suggested_water_liters: number | null;
  advice: string;
}

export interface CheckInResponse {
  stage: number;
  variables: CheckInVariable[];
}

export function checkIn(req: CheckInRequest): Promise<CheckInResponse> {
  return fetch(`${API_BASE}/api/season/checkin`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  }).then((r) => handle<CheckInResponse>(r));
}
