import type { PredictRequest, PredictResponse } from "../api";
import YieldRangeChart from "./YieldRangeChart";
import "./ResultsPanel.css";

interface Props {
  request: PredictRequest;
  response: PredictResponse;
}

export default function PredictResults({ request, response }: Props) {
  const { predicted_yield_per_ha, predicted_total_yield_kg, model_r2, interval_coverage_80pct, note } = response;

  return (
    <div className="rp-root">
      <p className="rp-context">
        Prediction for {request.hectares} ha in {request.agriblock} growing {request.variety}.
      </p>

      <div className="rp-verdict">
        <p className="rp-verdict-text">
          Predicted median: {Math.round(predicted_total_yield_kg.p50).toLocaleString()} kg total (
          {Math.round(predicted_yield_per_ha.p50).toLocaleString()} kg/ha)
        </p>
        <p className="rp-reference-note" style={{ margin: 0 }}>
          {note} Cross-validated: this model explains {Math.round(model_r2 * 100)}% of
          yield-per-hectare variation, and its 80% prediction interval actually contains the true
          value {Math.round(interval_coverage_80pct * 100)}% of the time on held-out data.
        </p>
      </div>

      <div className="rp-charts">
        <YieldRangeChart
          title="Predicted yield per hectare"
          unit="kg/ha"
          min={predicted_yield_per_ha.p10}
          p25={predicted_yield_per_ha.p25}
          p50={predicted_yield_per_ha.p50}
          p75={predicted_yield_per_ha.p75}
          max={predicted_yield_per_ha.p90}
          centerLabel="predicted"
          trackLabel="10th-90th percentile predicted range"
          bandLabel="typical predicted (25th-75th percentile)"
        />
        <YieldRangeChart
          title={`Predicted total yield for ${request.hectares} ha`}
          unit="kg"
          min={predicted_total_yield_kg.p10}
          p25={predicted_total_yield_kg.p25}
          p50={predicted_total_yield_kg.p50}
          p75={predicted_total_yield_kg.p75}
          max={predicted_total_yield_kg.p90}
          centerLabel="predicted"
          trackLabel="10th-90th percentile predicted range"
          bandLabel="typical predicted (25th-75th percentile)"
        />
      </div>
    </div>
  );
}
