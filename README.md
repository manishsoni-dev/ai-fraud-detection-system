# AI Fraud Detection System

> **End-to-end fraud risk platform** — ML pipeline · FastAPI · Rule Engine · Decision Policy · React Dashboard

A production-grade financial fraud detection system built to demonstrate how real fraud risk products work: not just a model score, but a full decision pipeline combining machine learning probability with auditable rule-based signals, policy calibration, and a live risk command-centre dashboard.

Built as a portfolio-quality project for a **Fraud Risk Engineer / ML Engineer** audience.

---

## Key Performance Metrics

Evaluated on a held-out test set from the PaySim financial transactions dataset (6.3M rows, ~0.13% fraud rate):

| Metric | Value |
|--------|-------|
| **Fraud capture rate** | 99.15% |
| **Fraud miss rate** | 0.85% |
| **Manual review rate** | 0.57% |
| **Review precision** | 63.73% |
| **Block precision** | 99.72% |
| ROC-AUC | 0.999 |
| Average Precision | 0.984 |

> These metrics reflect the **combined ML + rule-engine decision policy**, not the raw model output. A transaction that drains the sender's balance to zero is escalated to review even when the ML model assigns low probability.

---

## Architecture

```mermaid
flowchart TD
    A[Transaction Input\nJSON via POST /predict] --> B[FastAPI REST API]
    B --> C[Feature Engineering\nsrc/features.py]
    B --> D[Rule Engine\nsrc/predict.py]
    C --> E[ML Model\nImbPipeline · SMOTE · RandomForest]
    E --> F{Decision Policy\nmax of ML + Rule risk}
    D --> F
    F -->|combined < 0.55| G[✅ allow]
    F -->|rule_risk ≥ 0.55 or combined ≥ 0.55| H[🔶 review]
    F -->|ML=fraud and combined ≥ 0.80| I[🔴 block]
    F --> J[Analytical Reports\nreports/]
    J --> K[React Dashboard\nfrontend/ · Recharts · Tailwind]
```

**Two independent signals, one decision:**

| Signal | Source | Role |
|--------|--------|------|
| `fraud_probability` | ML model (RandomForest + SMOTE) | Learned from training data; captures complex feature interactions |
| `rule_risk_score` | Deterministic rules | Auditable, explainable; catches known fraud patterns regardless of ML probability |

`combined_risk = max(fraud_probability, rule_risk_score)` — rule-flagged transactions are **never silently approved** by a low model score.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| ML Pipeline | scikit-learn · imbalanced-learn · joblib |
| REST API | FastAPI · Uvicorn · Pydantic v2 |
| Frontend | React 18 · TypeScript · Vite · Tailwind CSS · Recharts |
| Testing | pytest · httpx · FastAPI TestClient |
| CI/CD | GitHub Actions |
| Container | Docker (multi-stage, non-root) |
| Dataset | PaySim synthetic financial transactions (Kaggle) |

---

## Repository Structure

```
ai-fraud-detection-system/
├── app/                    # FastAPI application
│   ├── main.py             # API routes (8 endpoints)
│   └── schemas.py          # Pydantic request/response models
├── src/                    # Python ML and analytics modules
│   ├── config.py           # Centralised configuration
│   ├── data_loader.py      # Fraud-aware two-pass CSV sampler
│   ├── features.py         # Feature engineering pipeline
│   ├── model.py            # ImbPipeline definition
│   ├── train.py            # Training loop + artifact serialisation
│   ├── evaluate.py         # Metrics, threshold sweep, plots
│   ├── predict.py          # Inference + rule engine + decision policy
│   ├── policy_evaluate.py  # Business-metric evaluation
│   ├── policy_calibrate.py # Threshold grid search
│   ├── rule_diagnostics.py # False-review root cause analysis
│   └── error_analysis.py   # Missed fraud + false block characterisation
├── frontend/               # React TypeScript dashboard
├── dashboard/              # Legacy Streamlit dashboard
├── tests/                  # 149 pytest tests (6 modules)
├── scripts/                # Shell scripts for every workflow step
├── docs/                   # Architecture docs + screenshots
├── reports/                # Generated at runtime (gitignored)
├── models/                 # Trained artifacts (gitignored)
├── data/                   # Raw dataset (gitignored)
├── Dockerfile              # Multi-stage production image
└── .github/workflows/ci.yml # CI: tests + frontend build
```

---

## Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- PaySim dataset CSV at `data/raw/transactions.csv` ([Kaggle link](https://www.kaggle.com/datasets/ealaxi/paysim1))

### 1. One-time setup

```bash
./scripts/setup.sh
source .venv/bin/activate
```

### 2. Train the model

```bash
./scripts/train.sh
```

This runs: data inspection → fraud-aware sampling → model training → cross-validation → evaluation reports → policy analysis.

### 3. Run the full demo

```bash
./scripts/demo.sh
```

| Service | URL |
|---------|-----|
| React Dashboard | http://localhost:5173 |
| API Swagger UI | http://127.0.0.1:8000/docs |
| API Health | http://127.0.0.1:8000/health |

---

## Scripts Reference

| Script | Purpose |
|--------|---------|
| `./scripts/setup.sh` | Create venv, install Python + Node deps, copy .env files |
| `./scripts/train.sh` | Full training pipeline: inspect → train → reports |
| `./scripts/demo.sh` | Start API + React frontend (Ctrl+C stops both) |
| `./scripts/run_backend.sh` | FastAPI server only (`PORT=` to customise) |
| `./scripts/run_frontend.sh` | React dev server only |
| `./scripts/run_reports.sh` | Re-generate all analytical reports |
| `./scripts/run_streamlit.sh` | Legacy Streamlit dashboard |

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness probe + model availability |
| `GET` | `/model-info` | Training run metadata |
| `GET` | `/threshold-info` | Active decision threshold and source |
| `POST` | `/predict` | Score a transaction → allow / review / block |
| `GET` | `/policy-metrics` | Business-metric summary over test set |
| `GET` | `/policy-recommendation` | Calibrated optimal thresholds |
| `GET` | `/rule-diagnostics` | False-review driver analysis |
| `GET` | `/error-analysis` | Missed frauds and false block breakdown |

### Example: Score a suspicious transaction

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 125000,
    "oldbalanceOrg": 125000,
    "newbalanceOrig": 0,
    "oldbalanceDest": 0,
    "newbalanceDest": 125000,
    "type": "TRANSFER"
  }'
```

```json
{
  "model_prediction": "legitimate",
  "fraud_probability": 0.08,
  "rule_risk_score": 0.65,
  "risk_level": "medium",
  "decision": "review",
  "reasons": [
    "Transaction type 'TRANSFER' is commonly associated with fraud.",
    "Sender account balance was completely drained.",
    "Rule-based risk score (0.65) is high despite a low ML probability."
  ]
}
```

> The ML model assigns only 8% fraud probability — but the rule engine detects a classic account-drain pattern and escalates to **review**. This is the key design insight of the system.

---

## Dashboard Pages

| Page | Description |
|------|-------------|
| **Executive Overview** | Fraud capture rate, miss rate, review rate, block precision at a glance |
| **Decision Breakdown** | Allow / Review / Block proportions with transaction volume context |
| **Policy Calibration** | Threshold grid search results and calibrated recommendations |
| **Rule Diagnostics** | Which rules drive the most false reviews — quantified by transaction type |
| **Error Analysis** | Characterisation of missed frauds, false blocks, and unnecessary reviews |
| **Live Risk Simulator** | Interactive form to score transactions in real-time against the live API |

---

## Screenshots

> Screenshots will be added after the first live demo run. Place PNGs in `docs/screenshots/` and embed below.

<!-- Replace these placeholders with actual screenshots after running the demo -->

| Page | Preview |
|------|---------|
| Executive Overview | `docs/screenshots/executive_overview.png` |
| Live Simulator | `docs/screenshots/live_simulator.png` |
| Rule Diagnostics | `docs/screenshots/rule_diagnostics.png` |
| Error Analysis | `docs/screenshots/error_analysis.png` |

---

## Fraud-Aware Sampling Strategy

Standard proportional sampling of 100k rows from a 6.3M-row dataset yields only ~26 fraud cases in the test set — far too few for reliable metric estimates.

This project uses a **two-pass chunk-based fraud-aware sampler**:

1. **Pass 1** — count total fraud and legitimate rows without loading the full file.
2. **Pass 2** — collect **every** fraud row and probabilistically sample a controlled number of legitimate rows.

| Strategy | Total rows | Fraud in test |
|----------|-----------|----------------|
| Proportional 100k | 100,000 | ~26 |
| **Fraud-aware (default)** | ~258,000 | **~1,640** |

This gives robust metric estimates and a meaningful threshold analysis.

---

## Repository Hygiene

This repository follows clean-repo practices appropriate for a portfolio or production codebase:

- ✅ **No raw dataset committed** — `data/raw/` is gitignored; download from Kaggle
- ✅ **No model artifacts committed** — `models/*.joblib` is gitignored; regenerate with `train.sh`
- ✅ **No generated reports committed** — `reports/` is gitignored; regenerated at runtime
- ✅ **No secrets committed** — `.env` is gitignored; `.env.example` provided
- ✅ **No `node_modules` or `dist`** — gitignored; `npm install` and `npm run build` on demand
- ✅ **CI passes on every push** — GitHub Actions runs 149 pytest tests + frontend build

---

## Testing

```bash
# Run all backend tests (149 tests across 6 modules)
pytest tests/ -v

# Compile-check all Python modules
python -m compileall src app dashboard

# Frontend build check
cd frontend && npm run build
```

---

## Docker

```bash
# Build image
docker build -t fraud-detection-api .

# Run with mounted model and reports volumes
docker run -p 8000:8000 \
  -v $(pwd)/models:/app/models:ro \
  -v $(pwd)/reports:/app/reports \
  fraud-detection-api
```

---

## Honest Limitations

- **Synthetic dataset only** — trained on PaySim, a simulation. Real-world fraud patterns differ and the model would need retraining on production data.
- **No authentication on the API** — the demo API is open. A production deployment would require API key / JWT auth middleware.
- **Single-model ensemble** — uses RandomForest only. A production system would typically compare multiple algorithms and use calibrated probabilities.
- **No online learning** — the model is a static artifact. Drift monitoring and periodic retraining are not implemented.
- **Rule weights are hand-tuned** — the rule engine uses fixed weights calibrated for PaySim patterns; production rules should be data-driven.

---

## Further Reading

- [docs/architecture.md](docs/architecture.md) — full system architecture with pipeline diagrams
- [frontend/README.md](frontend/README.md) — React dashboard setup and page reference
- [PROJECT_STATE.md](PROJECT_STATE.md) — development history and current status
