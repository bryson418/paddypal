import { useState } from "react";
import type { AssessRequest, Options } from "../api";
import "./FieldForm.css";

interface Props {
  options: Options;
  submitting: boolean;
  onSubmit: (req: AssessRequest) => void;
}

export default function FieldForm({ options, submitting, onSubmit }: Props) {
  const [agriblock, setAgriblock] = useState(options.agriblock[0]);
  const [variety, setVariety] = useState(options.variety[0]);
  const [soilType, setSoilType] = useState(options.soil_type[0]);
  const [nursery, setNursery] = useState(options.nursery[0]);
  const [hectares, setHectares] = useState("2");
  const [actualYield, setActualYield] = useState("");

  const ha = parseFloat(hectares);
  const yieldVal = parseFloat(actualYield);
  const impliedPerHa = ha > 0 && yieldVal > 0 ? yieldVal / ha : null;
  // Generous sanity band around real-world paddy yields, not this dataset's
  // narrower historical range — flags likely typos without rejecting outliers.
  const impliedLooksOff = impliedPerHa !== null && (impliedPerHa < 500 || impliedPerHa > 15000);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!ha || ha <= 0) return;
    const req: AssessRequest = {
      agriblock,
      variety,
      soil_type: soilType,
      nursery,
      hectares: ha,
    };
    if (actualYield.trim() !== "" && yieldVal > 0) {
      req.actual_yield_kg = yieldVal;
    }
    onSubmit(req);
  }

  return (
    <form className="ff-root" onSubmit={handleSubmit}>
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
            min="0.1"
            step="0.1"
            value={hectares}
            onChange={(e) => setHectares(e.target.value)}
            required
          />
        </label>

        <label className="ff-field">
          <span>Your actual yield (kg, optional)</span>
          <input
            type="number"
            min="0"
            step="1"
            placeholder="Leave blank to just see the expected range"
            value={actualYield}
            onChange={(e) => setActualYield(e.target.value)}
          />
          {impliedPerHa !== null && (
            <span className={impliedLooksOff ? "ff-hint ff-hint--warn" : "ff-hint"}>
              {impliedLooksOff
                ? `⚠ That's ${Math.round(impliedPerHa).toLocaleString()} kg/ha — double-check for a typo`
                : `≈ ${Math.round(impliedPerHa).toLocaleString()} kg/ha`}
            </span>
          )}
        </label>
      </div>

      <button type="submit" className="ff-submit" disabled={submitting}>
        {submitting ? "Checking…" : "Check my yield"}
      </button>
    </form>
  );
}
