# Deployment Guide

## Overview

The AI Fraud Detection System has three deployable components:

| Component | Technology | Recommended host |
|-----------|-----------|-----------------|
| FastAPI backend | Python + Uvicorn | Render · Railway · Fly.io |
| React dashboard | Vite static build | Vercel · Netlify · GitHub Pages |
| Streamlit dashboard (legacy) | Python | Streamlit Cloud |

The components are independent — you can deploy any combination.

---

## Local Demo (No Cloud Required)

```bash
# 1. Setup (one-time)
./scripts/setup.sh
source .venv/bin/activate

# 2. Train model (requires data/raw/transactions.csv from Kaggle)
./scripts/train.sh

# 3. Start everything
./scripts/demo.sh
# → React Dashboard  http://localhost:5173
# → API Swagger      http://127.0.0.1:8000/docs
```

---

## Model Artifact Strategy

**The trained model is not committed to git** (`models/*.joblib` is gitignored).

For deployment you have three options:

### Option A — GitHub Release Asset (Recommended for portfolio)

1. Train locally: `./scripts/train.sh`
2. Create a GitHub Release and upload `models/fraud_model.joblib` as a release asset.
3. Set on your backend host:
   ```
   MODEL_ARTIFACT_URL=https://github.com/your-user/your-repo/releases/download/v1.0/fraud_model.joblib
   ```

### Option B — Hugging Face Hub

1. Create a model repository on [huggingface.co](https://huggingface.co).
2. Upload `fraud_model.joblib` via the Hub UI or `huggingface_hub` CLI.
3. Set:
   ```
   MODEL_ARTIFACT_URL=https://huggingface.co/your-user/fraud-model/resolve/main/fraud_model.joblib
   ```

### Option C — Cloud Storage (S3, GCS, Azure Blob)

Generate a pre-signed URL and set it as `MODEL_ARTIFACT_URL`. Rotate as needed.

### How the download works

On startup, the FastAPI app calls `src.artifacts.ensure_model_artifact()`:
- If `models/fraud_model.joblib` already exists → use it (source: `local`).
- If missing and `MODEL_ARTIFACT_URL` is set → stream-download it (source: `downloaded`).
- If missing and no URL → start in degraded mode (source: `missing`); `/predict` returns 503.

Check status at any time:
```bash
curl https://your-api-domain/artifact-status
```

---

## Backend Deployment — Render

### Prerequisites
- GitHub repo connected to Render.
- Model artifact uploaded to a public URL.

### Steps

1. Create a new **Web Service** on [render.com](https://render.com).
2. Connect your GitHub repository.
3. Configure:

   | Setting | Value |
   |---------|-------|
   | Runtime | Python 3 |
   | Build command | `pip install -r requirements.txt` |
   | Start command | `bash scripts/start_backend_prod.sh` |

4. Set environment variables:

   ```
   PYTHONPATH=.
   MODEL_ARTIFACT_URL=<your-model-url>
   STRICT_MODEL_REQUIRED=true
   GENERATE_REPORTS_ON_STARTUP=true
   CORS_ALLOW_ORIGINS=https://your-frontend-domain.vercel.app
   ```

5. Deploy. The startup hook will download the model artifact automatically.

### Smoke test after deploy

```bash
BASE_URL=https://your-backend.onrender.com ./scripts/smoke_api.sh
```

---

## Backend Deployment — Railway

1. Create a new project from your GitHub repo.
2. Set the same environment variables as above.
3. Railway auto-detects Python; set start command in `railway.toml` if needed:
   ```toml
   [deploy]
   startCommand = "bash scripts/start_backend_prod.sh"
   ```

---

## Backend Deployment — Docker

```bash
# Build
docker build -t fraud-detection-api .

# Run locally with model mounted
docker run -p 8000:8000 \
  -v $(pwd)/models:/app/models:ro \
  -v $(pwd)/reports:/app/reports \
  fraud-detection-api

# Run in production (model downloads and reports generate on startup)
docker run -p 8000:8000 \
  -e MODEL_ARTIFACT_URL=https://your-model-url/fraud_model.joblib \
  -e STRICT_MODEL_REQUIRED=true \
  -e GENERATE_REPORTS_ON_STARTUP=true \
  -e CORS_ALLOW_ORIGINS=https://your-frontend.vercel.app \
  fraud-detection-api
```

---

## Frontend Deployment — Vercel

### Steps

1. Import your GitHub repo at [vercel.com](https://vercel.com).
2. Set root directory to `frontend/`.
3. Framework preset: **Vite**.
4. Add environment variable:
   ```
   VITE_API_BASE_URL=https://your-backend.onrender.com
   ```
5. Deploy. Vercel builds with `npm run build` and serves `dist/`.

### Alternative: Netlify

1. Build command: `cd frontend && npm install && npm run build`
2. Publish directory: `frontend/dist`
3. Set `VITE_API_BASE_URL` as a site environment variable.

---

## CORS Configuration

The backend reads allowed origins from `CORS_ALLOW_ORIGINS` (comma-separated):

```bash
# Local dev (default)
CORS_ALLOW_ORIGINS=http://localhost:5173,http://localhost:5174

# Production
CORS_ALLOW_ORIGINS=https://your-app.vercel.app
```

> Do **not** use `*` (wildcard) in production — it allows any origin to call your API.

If you see CORS errors in the browser:
1. Check that your frontend domain is listed in `CORS_ALLOW_ORIGINS` on the backend host.
2. Redeploy the backend after changing env vars.

---

## Required Environment Variables

### Backend

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PYTHONPATH` | Yes | `.` | Required for `src.*` imports |
| `MODEL_PATH` | No | `models/fraud_model.joblib` | Path to model artifact |
| `MODEL_ARTIFACT_URL` | For cloud | _(empty)_ | URL to download model on startup |
| `STRICT_MODEL_REQUIRED` | No | `false` | Fail startup if model missing |
| `CORS_ALLOW_ORIGINS` | Yes | localhost variants | Comma-separated allowed origins |
| `GENERATE_REPORTS_ON_STARTUP` | No | `false` | Dynamically generate missing reports on startup |

### Frontend

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `VITE_API_BASE_URL` | Yes | `http://127.0.0.1:8000` | Backend API base URL |

---

## Smoke Tests After Deployment

Run these against any deployed instance to verify it's healthy:

```bash
# Set your deployed backend URL
export BASE_URL=https://your-backend.onrender.com

# Health check
curl -sf "$BASE_URL/health" | python -m json.tool

# Artifact status
curl -sf "$BASE_URL/artifact-status" | python -m json.tool

# Report status
curl -sf "$BASE_URL/report-status" | python -m json.tool

# Policy recommendation (404 if reports not generated yet)
curl -s "$BASE_URL/policy-recommendation" | python -m json.tool

# Score a suspicious transaction
curl -sf -X POST "$BASE_URL/predict" \
  -H "Content-Type: application/json" \
  -d '{"amount":125000,"oldbalanceOrg":125000,"newbalanceOrig":0,"oldbalanceDest":0,"newbalanceDest":125000,"type":"TRANSFER"}' \
  | python -m json.tool
```

Or use the convenience script:

```bash
./scripts/smoke_api.sh
BASE_URL=https://your-backend.onrender.com ./scripts/smoke_api.sh
STRICT_REPORTS_REQUIRED=true BASE_URL=https://your-backend.onrender.com ./scripts/smoke_api.sh
```

---

## Report Bootstrap Strategy (Recommended for Cloud / Demo)

The policy/diagnostics/error-analysis endpoints (`/policy-metrics`, `/policy-recommendation`, etc.) serve pre-generated JSON reports. 

By default, these reports are gitignored. To ensure the API functions fully in a cloud environment (e.g. Render, Railway, Docker) without needing to commit generated files to git, you can enable the **Report Bootstrap Strategy**:

1. Set `GENERATE_REPORTS_ON_STARTUP=true` on your cloud host.
2. Ensure `MODEL_ARTIFACT_URL` is configured to download the model.
3. Configure the container/service to run the startup script: `bash scripts/start_backend_prod.sh`.

During startup, the system will download the model, then call `src.report_bootstrap.ensure_reports_if_enabled()`. This will run the analytical reports in dependency order:
1. `policy_evaluation.json` — via `src.policy_evaluate`
2. `rule_diagnostics.json` — via `src.rule_diagnostics`
3. `policy_recommendation.json` — via `src.policy_calibrate`
4. `error_analysis.json` — via `src.error_analysis`

If the model is not yet trained or missing, the system will log a warning and start FastAPI in a degraded mode (where endpoints return 404 for missing reports, but health checks and manual operations still work).

Check report availability status via the `/report-status` endpoint:
```bash
curl -sf "$BASE_URL/report-status" | python -m json.tool
```

The endpoint returns `reports_available`, `required_files`, `missing_files`,
`generate_reports_on_startup`, and a human-readable `message`. The smoke test
warns when reports are missing by default; set `STRICT_REPORTS_REQUIRED=true`
to fail the smoke test when any required report is unavailable.

### Alternative: Offline Report Commit
If you do not want to generate reports on startup, you can generate them locally and commit them using `--force`:
```bash
./scripts/train.sh
./scripts/run_reports.sh
git add -f reports/policy_evaluation.json reports/policy_recommendation.json reports/rule_diagnostics.json reports/error_analysis.json
git commit -m "chore: add pre-generated reports for offline deployment"
```
