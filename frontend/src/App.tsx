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

type Tab = "benchmark" | "predict" | "advice" | "season" | "methodology";

function App() {
  const [tab, setTab] = useState<Tab>("predict");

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
      <header className="app-header">
        <h1>Paddy Yield Check</h1>
        <p>
          Based on {"2,789"} historical field records from the Cuddalore delta region — compare
          your yield to similar farms, or get a prediction for a field you haven't harvested yet.
        </p>
      </header>

      <nav className="app-tabs">
        <button
          type="button"
          className={tab === "predict" ? "app-tab app-tab--active" : "app-tab"}
          onClick={() => setTab("predict")}
        >
          Predict my yield
        </button>
        <button
          type="button"
          className={tab === "season" ? "app-tab app-tab--active" : "app-tab"}
          onClick={() => setTab("season")}
        >
          Growing season
        </button>
        <button
          type="button"
          className={tab === "advice" ? "app-tab app-tab--active" : "app-tab"}
          onClick={() => setTab("advice")}
        >
          Ask for tips
        </button>
        <button
          type="button"
          className={tab === "benchmark" ? "app-tab app-tab--active" : "app-tab"}
          onClick={() => setTab("benchmark")}
        >
          Compare to similar farms
        </button>
        <button
          type="button"
          className={tab === "methodology" ? "app-tab app-tab--active" : "app-tab"}
          onClick={() => setTab("methodology")}
        >
          Methodology
        </button>
      </nav>

      <main className="app-main">
        {tab === "predict" && (
          <>
            {predictorLoadError && <p className="app-error">{predictorLoadError}</p>}
            {predictorOptions && (
              <PredictForm options={predictorOptions} submitting={predicting} onSubmit={handlePredict} />
            )}
            {predictError && <p className="app-error">{predictError}</p>}
            {predictResult && <PredictResults request={predictResult.request} response={predictResult.response} />}
          </>
        )}

        {tab === "season" && (
          <>
            {loadError && <p className="app-error">{loadError}</p>}
            {options && <SeasonTracker options={options} />}
          </>
        )}

        {tab === "advice" && (
          <>
            {loadError && <p className="app-error">{loadError}</p>}
            {options && <AdviceForm options={options} submitting={asking} onSubmit={handleAsk} />}
            {adviceError && <p className="app-error">{adviceError}</p>}
            {answer && <AdviceAnswer text={answer} />}
          </>
        )}

        {tab === "benchmark" && (
          <>
            {loadError && <p className="app-error">{loadError}</p>}
            {options && <FieldForm options={options} submitting={submitting} onSubmit={handleSubmit} />}
            {error && <p className="app-error">{error}</p>}
            {result && <ResultsPanel request={result.request} response={result.response} />}
          </>
        )}

        {tab === "methodology" && <Methodology />}
      </main>
    </div>
  );
}

export default App;
