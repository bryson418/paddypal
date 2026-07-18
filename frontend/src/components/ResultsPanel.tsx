import type { AssessRequest, AssessResponse } from "../api";
import YieldRangeChart from "./YieldRangeChart";
import "./ResultsPanel.css";

interface Props {
  request: AssessRequest;
  response: AssessResponse;
}

function statusFor(rank: number): "critical" | "warning" | "good" {
  if (rank < 10) return "critical";
  if (rank < 25) return "warning";
  return "good";
}

const RECIPE_LABELS: Record<string, string> = {
  "Seedrate(in Kg)": "Seed rate (kg/ha)",
  "LP_Mainfield(in Tonnes)": "Land prep, main field (t/ha)",
  DAP_20days: "DAP at 20 days (kg/ha)",
  Weed28D_thiobencarb: "Weedicide (thiobencarb) at 28 days (L/ha)",
  Urea_40Days: "Urea at 40 days (kg/ha)",
  Potassh_50Days: "Potash at 50 days (kg/ha)",
  Micronutrients_70Days: "Micronutrients at 70 days (kg/ha)",
  "Pest_60Day(in ml)": "Pesticide at 60 days (mL/ha)",
};

const WEATHER_WINDOW_LABELS = ["Days 1-30", "Days 31-60", "Days 61-90", "Days 91-120"];

export default function ResultsPanel({ request, response }: Props) {
  const { group, expected_yield_per_ha, expected_total_yield_kg, weather, recipe, assessment } = response;

  const status = assessment ? statusFor(assessment.percentile_rank) : undefined;

  return (
    <div className="rp-root">
      <p className="rp-context">
        Compared against <strong>{group.n} historical plots</strong> in {group.agriblock} growing{" "}
        {group.variety} on {group.soil_type} soil, {group.nursery}-sown.
      </p>

      {assessment && status && (
        <div className={`rp-verdict rp-verdict--${status}`}>
          <p className="rp-verdict-text">{assessment.verdict}</p>
          <div className="rp-gap-row">
            <div className="rp-gap-stat">
              <span className="rp-gap-label">Gap to median farm</span>
              <span className="rp-gap-value">
                {assessment.gap_to_median_kg >= 0
                  ? `${assessment.gap_to_median_kg.toLocaleString()} kg short (${assessment.gap_to_median_pct}%)`
                  : `${Math.abs(assessment.gap_to_median_kg).toLocaleString()} kg ahead (${Math.abs(assessment.gap_to_median_pct)}%)`}
              </span>
            </div>
            <div className="rp-gap-stat">
              <span className="rp-gap-label">Gap to top-quartile farms</span>
              <span className="rp-gap-value">
                {assessment.gap_to_top_quartile_kg >= 0
                  ? `${assessment.gap_to_top_quartile_kg.toLocaleString()} kg short (${assessment.gap_to_top_quartile_pct}%)`
                  : `${Math.abs(assessment.gap_to_top_quartile_kg).toLocaleString()} kg ahead (${Math.abs(assessment.gap_to_top_quartile_pct)}%)`}
              </span>
            </div>
          </div>
        </div>
      )}

      <div className="rp-charts">
        <YieldRangeChart
          title="Yield per hectare"
          unit="kg/ha"
          min={expected_yield_per_ha.min}
          p25={expected_yield_per_ha.p25}
          p50={expected_yield_per_ha.p50}
          p75={expected_yield_per_ha.p75}
          max={expected_yield_per_ha.max}
          markerValue={assessment?.yield_per_ha}
          markerLabel="your yield/ha"
          status={status}
        />
        <YieldRangeChart
          title={`Total yield for your ${request.hectares} ha`}
          unit="kg"
          min={expected_total_yield_kg.min}
          p25={expected_total_yield_kg.p25}
          p50={expected_total_yield_kg.p50}
          p75={expected_total_yield_kg.p75}
          max={expected_total_yield_kg.max}
          markerValue={request.actual_yield_kg}
          markerLabel="your total yield"
          status={status}
        />
      </div>

      <details className="rp-reference">
        <summary>Reference: standard input recipe &amp; typical weather for this group</summary>
        <p className="rp-reference-note">
          Every plot in this dataset was grown with the same fixed input schedule below — it
          doesn't vary by location or outcome, so it can't explain why your yield differs from
          others. It's shown here as agronomic reference only.
        </p>
        <table className="rp-table">
          <tbody>
            {Object.entries(recipe).map(([key, val]) => (
              <tr key={key}>
                <td>{RECIPE_LABELS[key] ?? key}</td>
                <td>{val}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <p className="rp-reference-note">
          Typical weather for {group.agriblock}, {group.nursery}-sown, across the growth cycle:
        </p>
        <div className="rp-table-scroll">
          <table className="rp-table rp-table--weather">
          <thead>
            <tr>
              <th>Window</th>
              <th>Rain (mm)</th>
              <th>Accum. intensity (mm)</th>
              <th>Min/Max temp (°C)</th>
              <th>Wind speed (knots)</th>
              <th>Humidity (%)</th>
            </tr>
          </thead>
          <tbody>
            {WEATHER_WINDOW_LABELS.map((label, i) => {
              const rainKeys = [
                "30DRain( in mm)",
                "30_50DRain( in mm)",
                "51_70DRain(in mm)",
                "71_105DRain(in mm)",
              ];
              const aiKeys = [
                "30DAI(in mm)",
                "30_50DAI(in mm)",
                "51_70AI(in mm)",
                "71_105DAI(in mm)",
              ];
              const minTempKeys = [
                "Min temp_D1_D30",
                "Min temp_D31_D60",
                "Min temp_D61_D90",
                "Min temp_D91_D120",
              ];
              const maxTempKeys = [
                "Max temp_D1_D30",
                "Max temp_D31_D60",
                "Max temp_D61_D90",
                "Max temp_D91_D120",
              ];
              const windKeys = [
                "Inst Wind Speed_D1_D30(in Knots)",
                "Inst Wind Speed_D31_D60(in Knots)",
                "Inst Wind Speed_D61_D90(in Knots)",
                "Inst Wind Speed_D91_D120(in Knots)",
              ];
              const rhKeys = [
                "Relative Humidity_D1_D30",
                "Relative Humidity_D31_D60",
                "Relative Humidity_D61_D90",
                "Relative Humidity_D91_D120",
              ];
              return (
                <tr key={label}>
                  <td>{label}</td>
                  <td>{weather[rainKeys[i]]}</td>
                  <td>{weather[aiKeys[i]]}</td>
                  <td>
                    {weather[minTempKeys[i]]} / {weather[maxTempKeys[i]]}
                  </td>
                  <td>{weather[windKeys[i]]}</td>
                  <td>{weather[rhKeys[i]]}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        </div>
      </details>
    </div>
  );
}
