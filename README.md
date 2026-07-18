# Paddy Yield Check

A paddy (rice) yield benchmarking and prediction tool built on 2,789 historical field records
from the Cuddalore/Kallakurichi region of Tamil Nadu, India. Compare your farm to historical
peers, get a cross-validated yield prediction, ask an LLM-backed advisor grounded in the real
statistics, and track a growing season against peer-group weather.

- `frontend/` — React + TypeScript + Vite
- `backend/` — FastAPI, serving a gradient-boosted quantile regression model plus benchmark data
- `analysis/` — the offline scripts that produced everything in `backend/app/data/*.json` and the
  trained model, from the raw dataset in `paddydataset.csv`

See the "Methodology" tab in the running app for a full explanation of every statistical method
used and its limitations.

## Running locally

**Backend** (needs Python 3.11+ and a free [Gemini API key](https://aistudio.google.com/apikey)
for the "Ask for tips" feature — everything else works without one):

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # then fill in GEMINI_API_KEY
.venv/bin/uvicorn app.main:app --reload --port 8000
```

**Frontend**:

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. It talks to the backend at `http://127.0.0.1:8000` by default (see
`frontend/src/api.ts`); override with a `VITE_API_BASE` env var if needed.

## Deploying

This deploys as two independent services: the backend (FastAPI) on **Render**, and the frontend
(static Vite build) on **Vercel**. Deploy the backend first — you'll need its URL for the
frontend's config.

### 1. Push to GitHub

Both platforms deploy by connecting to a GitHub repo:

```bash
git remote add origin <your-repo-url>
git push -u origin main
```

### 2. Backend on Render

A `render.yaml` Blueprint is already in the repo root, so:

1. On [Render](https://dashboard.render.com), click **New +** → **Blueprint**, and connect this
   repo. It will pick up `render.yaml` and create the web service automatically.
2. In the service's **Environment** tab, set:
   - `GEMINI_API_KEY` — your Gemini API key (same one from `backend/.env` locally)
   - `ALLOWED_ORIGINS` — leave as `http://localhost:5173,http://127.0.0.1:5173` for now; you'll
     update this after the frontend is deployed (step 4).
3. Deploy, then note the service's public URL (e.g. `https://paddy-yield-backend.onrender.com`).
   Render's free tier spins down after inactivity, so the first request after idle time can take
   ~30-60 seconds.

### 3. Frontend on Vercel

1. On [Vercel](https://vercel.com/new), import this repo, and set the **Root Directory** to
   `frontend` (Vercel auto-detects the Vite framework — no other config needed).
2. Add an environment variable: `VITE_API_BASE` = your Render backend URL from step 2 (no
   trailing slash).
3. Deploy, then note the resulting URL (e.g. `https://your-app.vercel.app`).

### 4. Close the loop: update the backend's CORS

Back on Render, update the `ALLOWED_ORIGINS` env var to your real Vercel URL (comma-separated if
you keep the local dev origins too), then let the service redeploy:

```
ALLOWED_ORIGINS=https://your-app.vercel.app,http://localhost:5173
```

Without this step, the deployed frontend's requests will be blocked by CORS.

### Regenerating the model / benchmark data

`backend/app/data/*.json` and `predictor_model.joblib` are committed directly (deterministic
outputs of `analysis/*.py` run against `paddydataset.csv`) so the backend works immediately
without a build-time data pipeline. If you change the dataset or the analysis scripts, regenerate
them locally and commit the results:

```bash
cd backend && .venv/bin/python ../analysis/train_model.py
.venv/bin/python ../analysis/train_predictor.py
.venv/bin/python ../analysis/weather_impact.py
.venv/bin/python ../analysis/anova_test.py
```

**`requirements.txt` is pinned to exact versions on purpose**, not a lower bound. `predictor_model.joblib` is a pickled scikit-learn object, and scikit-learn does not guarantee pickle compatibility across versions — installing a newer scikit-learn than the one that trained the model can fail to load it entirely (this actually happened during testing: 1.6.1 → 1.9.0 raised `AttributeError: Can't get attribute '_RemainderColsList'`). If you regenerate the model with a different scikit-learn version, re-pin `requirements.txt` to match what's in your venv (`uv pip list` or `pip freeze`) in the same commit.
