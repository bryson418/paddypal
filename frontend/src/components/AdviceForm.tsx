import { useState } from "react";
import type { AdviceRequest, Options } from "../api";
import "./FieldForm.css";

interface Props {
  options: Options;
  submitting: boolean;
  onSubmit: (req: AdviceRequest) => void;
}

const SUGGESTIONS = [
  "Which of my choices actually move the needle on yield?",
  "Is switching variety worth it for my location?",
  "How does my expected yield compare to the top quartile, and what would close the gap?",
];

export default function AdviceForm({ options, submitting, onSubmit }: Props) {
  const [agriblock, setAgriblock] = useState(options.agriblock[0]);
  const [variety, setVariety] = useState(options.variety[0]);
  const [soilType, setSoilType] = useState(options.soil_type[0]);
  const [nursery, setNursery] = useState(options.nursery[0]);
  const [hectares, setHectares] = useState("2");
  const [question, setQuestion] = useState("");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const ha = parseFloat(hectares);
    if (!ha || ha <= 0 || question.trim() === "") return;
    onSubmit({ agriblock, variety, soil_type: soilType, nursery, hectares: ha, question: question.trim() });
  }

  return (
    <form className="ff-root" onSubmit={handleSubmit}>
      <p className="ff-intro">
        Ask about your field profile and get an answer grounded in this tool's benchmark data and
        feature-selection results — not generic farming advice.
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
            min="0.1"
            step="0.1"
            value={hectares}
            onChange={(e) => setHectares(e.target.value)}
            required
          />
        </label>
      </div>

      <label className="ff-field">
        <span>Your question</span>
        <textarea
          rows={3}
          placeholder="e.g. Which features should I focus on to improve my yield?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          required
        />
      </label>
      <div className="ff-suggestions">
        {SUGGESTIONS.map((s) => (
          <button type="button" key={s} className="ff-suggestion" onClick={() => setQuestion(s)}>
            {s}
          </button>
        ))}
      </div>

      <button type="submit" className="ff-submit" disabled={submitting}>
        {submitting ? "Thinking…" : "Ask"}
      </button>
    </form>
  );
}
