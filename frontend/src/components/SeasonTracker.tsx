import { useState } from "react";
import type {
  CheckInResponse,
  Options,
  SeasonPlanResponse,
} from "../api";
import { checkIn, getSeasonPlan } from "../api";
import "../components/FieldForm.css";
import "./SeasonTracker.css";

interface Props {
  options: Options;
}

export default function SeasonTracker({ options }: Props) {
  const [agriblock, setAgriblock] = useState(options.agriblock[0]);
  const [variety, setVariety] = useState(options.variety[0]);
  const [soilType, setSoilType] = useState(options.soil_type[0]);
  const [nursery, setNursery] = useState(options.nursery[0]);
  const [hectares, setHectares] = useState("2");

  const [plan, setPlan] = useState<SeasonPlanResponse | null>(null);
  const [loadingPlan, setLoadingPlan] = useState(false);
  const [planError, setPlanError] = useState<string | null>(null);

  const [selectedStage, setSelectedStage] = useState<number | null>(null);
  const [observedValues, setObservedValues] = useState<Record<string, string>>({});
  const [checkinResult, setCheckinResult] = useState<CheckInResponse | null>(null);
  const [checkingIn, setCheckingIn] = useState(false);
  const [checkinError, setCheckinError] = useState<string | null>(null);
  const [selectedResultColumn, setSelectedResultColumn] = useState<string | null>(null);

  function handleLoadPlan(e: React.FormEvent) {
    e.preventDefault();
    const ha = parseFloat(hectares);
    if (!ha || ha <= 0) return;
    setLoadingPlan(true);
    setPlanError(null);
    setCheckinResult(null);
    setSelectedStage(null);
    getSeasonPlan({ agriblock, variety, soil_type: soilType, nursery, hectares: ha })
      .then(setPlan)
      .catch((e) => setPlanError(e.message ?? "Something went wrong."))
      .finally(() => setLoadingPlan(false));
  }

  function openStage(stage: number) {
    setSelectedStage(stage);
    setObservedValues({});
    setCheckinResult(null);
    setCheckinError(null);
  }

  function handleCheckIn(e: React.FormEvent) {
    e.preventDefault();
    if (selectedStage === null || !plan) return;
    const stageInfo = plan.stages.find((s) => s.stage === selectedStage);
    if (!stageInfo) return;
    const observed: Record<string, number> = {};
    for (const v of stageInfo.variables) {
      const raw = observedValues[v.column];
      if (raw !== undefined && raw.trim() !== "") {
        observed[v.column] = parseFloat(raw);
      }
    }
    if (Object.keys(observed).length === 0) return;

    const ha = parseFloat(hectares);
    setCheckingIn(true);
    setCheckinError(null);
    checkIn({ agriblock, variety, soil_type: soilType, nursery, hectares: ha, stage: selectedStage, observed })
      .then((res) => {
        setCheckinResult(res);
        setSelectedResultColumn(res.variables[0]?.column ?? null);
      })
      .catch((e) => setCheckinError(e.message ?? "Something went wrong."))
      .finally(() => setCheckingIn(false));
  }

  return (
    <div className="st-root">
      <form className="ff-root" onSubmit={handleLoadPlan}>
        <p className="ff-intro">
          Get your input schedule for the season, then check in partway through with the weather
          you actually observed to see its estimated effect on your yield.
        </p>
        <div className="ff-grid">
          <label className="ff-field">
            <span>Location (Agriblock)</span>
            <select value={agriblock} onChange={(e) => setAgriblock(e.target.value)}>
              {options.agriblock.map((v) => (
                <option key={v} value={v}>{v}</option>
              ))}
            </select>
          </label>
          <label className="ff-field">
            <span>Paddy variety</span>
            <select value={variety} onChange={(e) => setVariety(e.target.value)}>
              {options.variety.map((v) => (
                <option key={v} value={v}>{v}</option>
              ))}
            </select>
          </label>
          <label className="ff-field">
            <span>Soil type</span>
            <select value={soilType} onChange={(e) => setSoilType(e.target.value)}>
              {options.soil_type.map((v) => (
                <option key={v} value={v}>{v}</option>
              ))}
            </select>
          </label>
          <label className="ff-field">
            <span>Sowing method</span>
            <select value={nursery} onChange={(e) => setNursery(e.target.value)}>
              {options.nursery.map((v) => (
                <option key={v} value={v}>{v === "wet" ? "Wet-sown nursery" : "Dry-sown nursery"}</option>
              ))}
            </select>
          </label>
          <label className="ff-field">
            <span>Farm size (hectares)</span>
            <input type="number" min="0.1" step="0.1" value={hectares} onChange={(e) => setHectares(e.target.value)} required />
          </label>
        </div>
        <button type="submit" className="ff-submit" disabled={loadingPlan}>
          {loadingPlan ? "Loading…" : "Load my season plan"}
        </button>
      </form>

      {planError && <p className="app-error">{planError}</p>}

      {plan && (
        <div className="st-plan">
          <div className="st-schedule ff-root">
            <h3>Input schedule</h3>
            <ul className="st-schedule-list">
              {plan.schedule.map((item) => (
                <li key={item.label}>
                  <span className="st-day">Day {item.day}</span>
                  <span className="st-label">{item.label}</span>
                  <span className="st-amount">{item.amount} {item.unit}</span>
                </li>
              ))}
            </ul>
            {plan.group_n !== null && (
              <p className="ff-hint">Based on {plan.group_n} historical farms matching your profile.</p>
            )}
          </div>

          <div className="st-stages ff-root">
            <h3>Weather check-in</h3>
            <p className="ff-intro">
              Once a stage has passed, enter what you actually observed to see its estimated effect
              on your yield.
            </p>
            <div className="st-stage-buttons">
              {plan.stages.map((s) => (
                <button
                  type="button"
                  key={s.stage}
                  className={selectedStage === s.stage ? "st-stage-btn st-stage-btn--active" : "st-stage-btn"}
                  onClick={() => openStage(s.stage)}
                >
                  {s.name}
                </button>
              ))}
            </div>

            {selectedStage !== null && (
              <form className="st-checkin-form" onSubmit={handleCheckIn}>
                {plan.stages
                  .find((s) => s.stage === selectedStage)!
                  .variables.map((v) => (
                    <label className="ff-field" key={v.column}>
                      <span>
                        {v.label} (days {v.days})
                      </span>
                      <input
                        type="number"
                        step="0.1"
                        placeholder={v.historical_mean !== null ? `typical: ${v.historical_mean}` : ""}
                        value={observedValues[v.column] ?? ""}
                        onChange={(e) => setObservedValues({ ...observedValues, [v.column]: e.target.value })}
                      />
                    </label>
                  ))}
                <button type="submit" className="ff-submit" disabled={checkingIn}>
                  {checkingIn ? "Checking…" : "Check in"}
                </button>
              </form>
            )}

            {checkinError && <p className="app-error">{checkinError}</p>}

            {checkinResult && (
              <div className="st-results">
                <div className="st-result-tabs">
                  {checkinResult.variables.map((v) => (
                    <button
                      type="button"
                      key={v.column}
                      className={
                        selectedResultColumn === v.column
                          ? "st-result-tab st-result-tab--active"
                          : "st-result-tab"
                      }
                      onClick={() => setSelectedResultColumn(v.column)}
                    >
                      {v.label}
                    </button>
                  ))}
                </div>

                {(() => {
                  const v = checkinResult.variables.find((v) => v.column === selectedResultColumn);
                  if (!v) return null;
                  return (
                    <div className={v.actionable ? "st-advice-item st-advice-item--actionable" : "st-advice-item"}>
                      {v.historical_mean !== null && (
                        <p className="st-gap">
                          Observed {v.observed}
                          {v.gap !== null && v.gap !== 0
                            ? ` (${v.gap > 0 ? "+" : ""}${v.gap} vs. typical ${v.historical_mean})`
                            : ` (typical: ${v.historical_mean})`}
                        </p>
                      )}
                      <p style={{ margin: "10px 0 0" }}>{v.advice}</p>
                    </div>
                  );
                })()}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
