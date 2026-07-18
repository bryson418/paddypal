import { useEffect, useState } from "react";
import { assess, fetchOptions, fetchPredictorOptions, getAdvice, predict } from "./api";
import type {
  AdviceRequest,
  AssessRequest,
  AssessResponse,
  Options,
  PredictorOptions,
  PredictRequest,
  PredictResponse,
} from "./api";
import FieldForm from "./components/FieldForm";
import ResultsPanel from "./components/ResultsPanel";
import PredictForm from "./components/PredictForm";
import PredictResults from "./components/PredictResults";
import AdviceForm from "./components/AdviceForm";
import AdviceAnswer from "./components/AdviceAnswer";
import SeasonTracker from "./components/SeasonTracker";
import Methodology from "./components/Methodology";
import "./App.css";

const NAV_LINKS = [
  { id: "about", label: "About" },
  { id: "predict", label: "Predict" },
  { id: "compare", label: "Compare" },
  { id: "season", label: "Season" },
  { id: "ask", label: "Ask AI" },
  { id: "methodology", label: "Methodology" },
];

function App() {
  const [options, setOptions] = useState<Options | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<{ request: AssessRequest; response: AssessResponse } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [predictorOptions, setPredictorOptions] = useState<PredictorOptions | null>(null);
  const [predictorLoadError, setPredictorLoadError] = useState<string | null>(null);
  const [predicting, setPredicting] = useState(false);
  const [predictResult, setPredictResult] = useState<{ request: PredictRequest; response: PredictResponse } | null>(null);
  const [predictError, setPredictError] = useState<string | null>(null);

  const [asking, setAsking] = useState(false);
  const [answer, setAnswer] = useState<string | null>(null);
  const [adviceError, setAdviceError] = useState<string | null>(null);

  useEffect(() => {
    fetchOptions()
      .then(setOptions)
      .catch((e) => setLoadError(e.message ?? "Could not load form options."));
    fetchPredictorOptions()
      .then(setPredictorOptions)
      .catch((e) => setPredictorLoadError(e.message ?? "Could not load predictor options."));
  }, []);

  function handleSubmit(req: AssessRequest) {
    setSubmitting(true);
    setError(null);
    assess(req)
      .then((response) => setResult({ request: req, response }))
      .catch((e) => setError(e.message ?? "Something went wrong."))
      .finally(() => setSubmitting(false));
  }

  function handlePredict(req: PredictRequest) {
    setPredicting(true);
    setPredictError(null);
    predict(req)
      .then((response) => setPredictResult({ request: req, response }))
      .catch((e) => setPredictError(e.message ?? "Something went wrong."))
      .finally(() => setPredicting(false));
  }

  function handleAsk(req: AdviceRequest) {
    setAsking(true);
    setAdviceError(null);
    setAnswer(null);
    getAdvice(req)
      .then((res) => setAnswer(res.answer))
      .catch((e) => setAdviceError(e.message ?? "Something went wrong."))
      .finally(() => setAsking(false));
  }

  return (
    <div className="app-root">
      <nav className="app-nav">
        <a className="app-logo" href="#about">
          Paddy <span>Pal</span>
        </a>
        <div className="app-nav-links">
          {NAV_LINKS.map((link) => (
            <a key={link.id} href={`#${link.id}`} className="app-nav-link">
              {link.label}
            </a>
          ))}
        </div>
      </nav>

      <main className="app-main">
        <section id="about" className="app-section app-hero">
          <h1>Paddy Pal</h1>
          <p className="app-hero-sub">
            A yield benchmarking and prediction tool for paddy (rice) farmers, built on 2,789
            historical field records from the Cuddalore and Kallakurichi districts of Tamil Nadu,
            India.
          </p>

          <div className="app-about-grid">
            <div>
              <h3>What is paddy, and why does it matter?</h3>
              <p>
                Paddy is rice still in its husk after harvesting — the staple grain for roughly
                half the world's population, and one of the most important food-security crops in
                South and Southeast Asia. In India, paddy is grown predominantly during the{" "}
                <strong>Kharif season</strong> (the June–September monsoon), with regional
                varieties bred for local soil, water availability, and climate.
              </p>
              <p>
                Beyond the grain itself, paddy cultivation supports rural economies through its
                byproducts — straw for fodder and bedding, husk for fuel and construction material
                — and shapes irrigation planning, labor cycles, and land use across entire farming
                districts.
              </p>
            </div>
            <div>
              <h3>The research behind this tool</h3>
              <p>
                Paddy Pal is built on{" "}
                <a href="/paddy_paper.pdf" target="_blank" rel="noopener noreferrer">
                  Muthukumaran et al. (2023), "A Hybrid Machine Learning Model with Combined
                  Wrapper Feature Selection Techniques to Improve the Yield of Paddy"
                </a>{" "}
                (IJECE 10(12)) — a paper proposing a five-method feature-selection ensemble and a
                decision-tree-based recommendation approach for paddy yield.
              </p>
              <p>
                Rather than taking that methodology on faith, every technique here was
                independently re-implemented and re-tested against 2,789 real field records —
                including the cases where the honest result was "this doesn't actually work on
                this data." See the <a href="#methodology">Methodology</a> section for the full
                account, caveats included.
              </p>
            </div>
          </div>
        </section>

        <section id="predict" className="app-section">
          <h2>Predict my yield</h2>
          <p className="app-section-intro">
            Get a cross-validated yield prediction for a field you haven't harvested yet, from the
            five factors known before planting.
          </p>
          {predictorLoadError && <p className="app-error">{predictorLoadError}</p>}
          {predictorOptions && (
            <PredictForm options={predictorOptions} submitting={predicting} onSubmit={handlePredict} />
          )}
          {predictError && <p className="app-error">{predictError}</p>}
          {predictResult && <PredictResults request={predictResult.request} response={predictResult.response} />}
        </section>

        <section id="compare" className="app-section">
          <h2>Compare to similar farms</h2>
          <p className="app-section-intro">
            See where your actual yield ranks against historical peers who share your location,
            variety, soil type, and sowing method.
          </p>
          {loadError && <p className="app-error">{loadError}</p>}
          {options && <FieldForm options={options} submitting={submitting} onSubmit={handleSubmit} />}
          {error && <p className="app-error">{error}</p>}
          {result && <ResultsPanel request={result.request} response={result.response} />}
        </section>

        <section id="season" className="app-section">
          <h2>Growing season tracker</h2>
          <p className="app-section-intro">
            Get your input schedule for the season, then check in partway through with what you
            actually observed.
          </p>
          {loadError && <p className="app-error">{loadError}</p>}
          {options && <SeasonTracker options={options} />}
        </section>

        <section id="ask" className="app-section">
          <h2>Ask Paddy Pal</h2>
          <p className="app-section-intro">
            Ask about your field profile and get an answer grounded in this tool's benchmark data
            and statistical results — not generic farming advice.
          </p>
          {loadError && <p className="app-error">{loadError}</p>}
          {options && <AdviceForm options={options} submitting={asking} onSubmit={handleAsk} />}
          {adviceError && <p className="app-error">{adviceError}</p>}
          {answer && <AdviceAnswer text={answer} />}
        </section>

        <section id="methodology" className="app-section">
          <h2>Methodology</h2>
          <Methodology />
        </section>
      </main>

      <footer className="app-footer">
        <p>
          Built on Muthukumaran et al. (2023), IJECE 10(12), 45-61 —{" "}
          <a href="/paddy_paper.pdf" target="_blank" rel="noopener noreferrer">
            read the paper (PDF)
          </a>
          .
        </p>
      </footer>
    </div>
  );
}

export default App;
