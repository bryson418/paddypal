import { useState } from "react";
import type { PredictorOptions, PredictRequest } from "../api";
import "./FieldForm.css";

interface Props {
  options: PredictorOptions;
  submitting: boolean;
  onSubmit: (req: PredictRequest) => void;
}

export default function PredictForm({ options, submitting, onSubmit }: Props) {
  const [agriblock, setAgriblock] = useState(options.agriblock[0]);
  const [variety, setVariety] = useState(options.variety[0]);
  const [soilType, setSoilType] = useState(options.soil_type[0]);
  const [nursery, setNursery] = useState(options.nursery[0]);
  const [hectares, setHectares] = useState("2");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const ha = parseFloat(hectares);
    if (!ha || ha <= 0) return;
    onSubmit({ agriblock, variety, soil_type: soilType, nursery, hectares: ha });
  }

  return (
    <form className="ff-root" onSubmit={handleSubmit}>
      <p className="ff-intro">
        These five fields are the ones that carry real predictive signal in the historical data —
        confirmed by testing several feature-selection methods against each other. Weather and
        post-harvest measurements were selected too but are left out here: they aren't known yet
        when you're deciding what to plant.
      </p>
      <div className="ff-grid">
        <label className="ff-field">
          <span>Location (Agriblock)</span>
          <select value={agriblock} onChange={(e) => setAgriblock(e.target.value)}>
            {options.agriblock.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <label className="ff-field">
          <span>Paddy variety</span>
          <select value={variety} onChange={(e) => setVariety(e.target.value)}>
            {options.variety.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <label className="ff-field">
          <span>Soil type</span>
          <select value={soilType} onChange={(e) => setSoilType(e.target.value)}>
            {options.soil_type.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <label className="ff-field">
          <span>Sowing method</span>
          <select value={nursery} onChange={(e) => setNursery(e.target.value)}>
            {options.nursery.map((v) => (
              <option key={v} value={v}>
                {v === "wet" ? "Wet-sown nursery" : "Dry-sown nursery"}
              </option>
            ))}
          </select>
        </label>

        <label className="ff-field">
          <span>Farm size (hectares)</span>
          <input
            type="number"
            min={options.hectares_range[0]}
            max={options.hectares_range[1]}
            step="0.1"
            value={hectares}
            onChange={(e) => setHectares(e.target.value)}
            required
          />
          <span className="ff-hint">
            Historical data covers {options.hectares_range[0]}-{options.hectares_range[1]} ha
          </span>
        </label>
      </div>

      <button type="submit" className="ff-submit" disabled={submitting}>
        {submitting ? "Predicting…" : "Predict my yield"}
      </button>
    </form>
  );
}
