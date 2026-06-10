# AI Fraud Detection System

Objective: Professional fraud detection system with ML training pipeline and a FastAPI REST API for real-time transaction scoring.

## Overview

AI Fraud Detection System trains and evaluates a machine learning pipeline for identifying suspicious financial transactions from tabular transaction data. The project includes data inspection, memory-aware loading, model training, evaluation reports, and threshold analysis for fraud-focused precision and recall tradeoffs.

## Features

- Dataset schema validation before training
- Memory-efficient CSV loading for large transaction files
- Stratified sampling for imbalanced fraud labels
- Model training with reusable pipeline artifacts
- Evaluation metrics, plots, and threshold analysis reports
- Configurable duplicate-row handling

## Tech Stack

- Python
- pandas, NumPy, scikit-learn, imbalanced-learn
- Matplotlib and evaluation reporting utilities
- joblib model artifacts

## Dataset Setup

Place your raw transactions CSV at:

```
data/raw/transactions.csv
```

Requirements:

- The target column must be named `isFraud` and contain binary values `0` and `1`.
- Required columns:
	- `amount`
	- `oldbalanceOrg`
	- `newbalanceOrig`
	- `oldbalanceDest`
	- `newbalanceDest`
	- `isFraud`
- Optional columns:
	- `step`, `type`, `nameOrig`, `nameDest`, `isFlaggedFraud`

Before training, run the dataset inspector to validate and review the data:

```bash
python -m src.inspect_data
```

After inspection and validation, run training:

```bash
python main.py
```

## Notes on safe local training

- **Why `nameOrig` and `nameDest` are dropped:** These columns are high-cardinality identifiers (user/account IDs). One-hot encoding them would create millions of sparse features, drastically increasing memory and CPU usage and likely making training infeasible on a local machine. The pipeline drops these columns before preprocessing to avoid that problem.

- **Why we use a stratified sample by default:** The dataset is very large and highly imbalanced (fraud rate ~0.13%). To make local development fast and reproducible, training uses a stratified sample that preserves the target distribution. This keeps evaluation meaningful while limiting compute and memory use.

- **How to change the sample size:** The default sample size is controlled by `TRAIN_SAMPLE_SIZE` in `src/config.py`. Set it to `None` to disable sampling and train on the full dataset (warning below), or change it to a different integer to adjust the number of rows used for training.

- **Warning about full-dataset training:** Training on the entire dataset may be expensive or infeasible on a developer laptop. If you set `TRAIN_SAMPLE_SIZE` to `None` or a value larger than the dataset, expect long runtimes, high memory usage, and possible swapping.

## Quick commands

- Inspect the dataset (validates schema and prints a short report):

```bash
python -m src.inspect_data
```

- Train safely using the default stratified sample:

```bash
python main.py
```

## Memory-efficient loading

- **Why:** The raw CSV can be very large (~6.3M rows). Loading the full file into memory before dropping unused columns and sampling is inefficient and may cause out-of-memory conditions on laptops.
- **How it works:** When `USE_MEMORY_EFFICIENT_LOADING` is enabled in `src/config.py` and the raw CSV is larger than `MEMORY_EFFICIENT_FILE_SIZE_MB`, the training loader reads the CSV in chunks (`DATA_CHUNK_SIZE`) and only loads the columns required for training. A two-pass, class-preserving sampling strategy ensures the sampled training set preserves the fraud class distribution.
- **How to disable:** Set `USE_MEMORY_EFFICIENT_LOADING = False` in `src/config.py` or increase `MEMORY_EFFICIENT_FILE_SIZE_MB` to a larger value.
- **How to tune sizes:** Adjust `TRAIN_SAMPLE_SIZE` and `DATA_CHUNK_SIZE` in `src/config.py` to control how many rows are sampled and how large each read chunk is.

See `PROJECT_STATE.md` for a short snapshot of project status and next steps.

## Status

Professional local-development scaffold. Production deployment, monitoring, and live transaction integrations are intentionally outside the current scope.

## Duplicate-row handling

- **Why duplicate-looking rows can appear:** When `nameOrig` and `nameDest` are dropped (they are high-cardinality identifiers), multiple transactions that differed only by those identifiers may become identical across the remaining training columns. These are not true duplicates in the raw data, but they *look* like duplicates after column selection.
- **Policy:** The pipeline exposes `DUPLICATE_ROW_POLICY` in `src/config.py` with options `error|warn|drop|ignore`. The default is `warn` so that training continues but you are notified. Set to `drop` to remove exact duplicates after column selection, or `error` to block training when duplicates are present.
- **Recommended:** Keep the default `warn` for local development; consider `drop` when you want deterministic deduplication after column selection.

## Evaluation and threshold tuning

Running `python main.py` now performs training followed by evaluation on a held-out
test set and a threshold analysis sweep. The saved model artifact includes the
trained pipeline and the test split so evaluation does not retrain the model.

Model artifact contents (saved to `models/fraud_model.joblib`):

- `model`: the trained pipeline
- `X_test`, `y_test`: held-out test split used for final evaluation
- `feature_columns`: list of feature column names used during training
- `train_sample_size`, `random_state`, `test_size`: metadata about the run

Reports and plots produced (saved under `reports/`):

- `cv_metrics.json` — cross-validation metrics collected during training
- `metrics.json` — evaluation metrics on the held-out test set
- `classification_report.txt` — textual classification report
- `confusion_matrix.png` — confusion matrix visualization
- `roc_curve.png` — ROC curve plot
- `precision_recall_curve.png` — precision-recall curve plot
- `threshold_analysis.csv` — per-threshold precision/recall/F1 table

To reproduce training + evaluation locally:

```bash
python main.py
```

To run evaluation only (when you already have `models/fraud_model.joblib`):

```bash
python -c "from src.evaluate import evaluate_model; evaluate_model(0.5)"
```

To run threshold analysis only:

```bash
python -c "from src.evaluate import analyze_thresholds; analyze_thresholds()"
```

## Fraud-Aware Sampling Strategy

### The problem with proportional sampling

Financial fraud datasets are highly imbalanced. In the PaySim dataset the
fraud rate is approximately **0.129%**. A proportional stratified sample of
100,000 rows therefore contains only about **129 fraud examples**. After an
80/20 train/test split the held-out test set retains approximately **26 fraud
rows** — far too few for reliable estimates of precision, recall, or ROC-AUC.

### The improved strategy

The default sampling strategy (`SAMPLING_STRATEGY = "fraud_aware"` in
`src/config.py`) uses a two-pass, chunk-based approach:

1. **Pass 1** — count total fraud and legitimate rows in the CSV without
   loading the file into memory.
2. **Pass 2** — collect **every** fraud row (subject to optional
   `MAX_FRAUD_ROWS` cap) and probabilistically sample a controlled number of
   legitimate rows (`LEGIT_SAMPLE_SIZE`, default 250,000).

With the full PaySim dataset (~6.3M rows, ~8,200 fraud cases) this produces a
training set of roughly **258,000 rows** containing **all 8,200 fraud cases**.
The 80/20 test split then holds out approximately **1,600 fraud examples**,
giving robust metric estimates.

| Strategy       | Total rows | Fraud in train | Fraud in test |
|----------------|-----------|----------------|---------------|
| Proportional 100k | 100,000 | ~103 | ~26 |
| Fraud-aware (default) | ~258,000 | ~6,560 | ~1,640 |

### Commands

Profile the dataset before training:

```bash
python -m src.data_profile
```

Train with the fraud-aware strategy:

```bash
python main.py
```

Analyze thresholds after training:

```bash
python -c "from src.evaluate import analyze_thresholds; analyze_thresholds()"
```

### Switching back to proportional sampling

Edit `src/config.py` and set:

```python
SAMPLING_STRATEGY = "proportional"
```

### Why accuracy is not reported

Accuracy is a misleading metric for imbalanced classification. A model that
always predicts "legitimate" achieves >99.8% accuracy while missing every
single fraud case. This project reports **precision, recall, F1-score,
ROC-AUC, and average precision** as the headline metrics because they
directly measure the trade-off between catching fraud and minimising false
alarms.

### Data and model artifact hygiene

- **Do not commit `data/raw/transactions.csv`** to version control. The raw
  dataset can be several hundred MB and should be obtained from its original
  source (e.g. Kaggle PaySim).
- **Do not commit `models/*.joblib`** unless you are intentionally sharing a
  lightweight demo model. Trained artifacts can be large and contain the
  full test split, which may include sensitive synthetic data.

Both paths are already excluded by `.gitignore`.

## Decision Policy Evaluation

Model metrics (like precision and recall) alone are not enough for fraud systems because they don't capture the business action taken on a transaction. This project evaluates business outcomes using three final decisions: **allow**, **review**, and **block**.

Important policy metrics include:
- **Fraud capture rate**: The percentage of true fraud cases successfully intercepted (either blocked or sent to review).
- **Fraud miss rate**: The percentage of true fraud cases incorrectly allowed.
- **Manual review rate**: The percentage of all transactions flagged for human review (a key operational cost driver).
- **Block precision**: The percentage of blocked transactions that were actually fraudulent.
- **Review precision**: The percentage of reviewed transactions that were actually fraudulent.
- **Legitimate review rate**: The percentage of legitimate transactions subjected to unnecessary review friction.

> **Note**: A transaction sent to "review" is not a "false prediction" if it's legitimate; it's a risk-control action that requires manual verification.

### Run evaluation

If a trained model artifact is available, evaluate the policy on the held-out test set:

```bash
python -m src.policy_evaluate
```

This will generate `reports/policy_evaluation.json` and a detailed `reports/policy_evaluation.csv`.

### Policy Calibration

The default policy thresholds may send too many legitimate transactions to manual review. To search for optimal thresholds that balance fraud capture with human workload, run:

```bash
python -m src.policy_calibrate
```

This generates `reports/policy_recommendation.json` and `reports/policy_calibration.csv`. Once generated, the prediction endpoint will automatically use the recommended thresholds instead of the conservative defaults.

### API endpoint

Once the reports are generated, you can query the metrics and recommendations via the API:

```bash
curl http://127.0.0.1:8000/policy-metrics
curl http://127.0.0.1:8000/policy-recommendation
```

## REST API Usage

The project ships a FastAPI REST API that can score individual transactions in real-time without retraining.

### Start the server

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.
Interactive docs (Swagger UI) are at `http://127.0.0.1:8000/docs`.

### Health check

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "AI Fraud Detection Risk Engine",
  "model_loaded": true
}
```

### Active threshold info

```bash
curl http://127.0.0.1:8000/threshold-info
```

Expected response:

```json
{
  "threshold_used_by_prediction": 0.5,
  "threshold_source": "default_config",
  "default_threshold": 0.5,
  "threshold_summary_available": false
}
```

### Model metadata

```bash
curl http://127.0.0.1:8000/model-info
```

### Score a transaction

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 125000,
    "oldbalanceOrg": 125000,
    "newbalanceOrig": 0,
    "oldbalanceDest": 0,
    "newbalanceDest": 125000,
    "step": 10,
    "type": "TRANSFER",
    "isFlaggedFraud": 0
  }'
```

Expected response shape:

```json
{
  "model_prediction": "legitimate",
  "fraud_probability": 0.08,
  "rule_risk_score": 0.65,
  "risk_level": "medium",
  "decision": "review",
  "threshold_used": 0.5,
  "reasons": [
    "ML model fraud probability (8.0%) is below the decision threshold (0.50).",
    "Transaction type 'TRANSFER' is commonly associated with fraud.",
    "Sender account balance was completely drained: amount equals the full opening balance.",
    "Funds were received by a destination account that had a zero balance (potential mule account).",
    "Transaction amount (125,000) is high and warrants additional scrutiny.",
    "Model probability is below the fraud threshold, but rule-based checks indicate manual review."
  ],
  "decision_basis": [
    "Rule-based risk score (0.65) is high (>=0.55) despite a low ML probability.",
    "Model probability is below the fraud threshold, but rule-based checks indicate manual review."
  ]
}
```

**Required fields:** `amount`, `oldbalanceOrg`, `newbalanceOrig`, `oldbalanceDest`, `newbalanceDest`

**Optional fields (with defaults):** `step` (0), `type` ("UNKNOWN"), `isFlaggedFraud` (0)

### API endpoints summary

| Method | Path              | Description                                          |
|--------|-------------------|------------------------------------------------------|
| GET    | `/health`         | Service liveness and model availability check        |
| GET    | `/model-info`     | Metadata from the trained model artifact             |
| GET    | `/threshold-info` | Active decision threshold and its source             |
| GET    | `/policy-metrics` | Summary metrics from the decision policy evaluation  |
| GET    | `/policy-recommendation`| Recommended risk thresholds based on calibration|
| POST   | `/predict`        | Score a single transaction for fraud risk            |

### Runtime smoke test

When the raw dataset is available, run a quick end-to-end sanity check:

```bash
python -m src.runtime_smoke_test
```

This samples real fraud and legitimate transactions, runs the full prediction pipeline on each, and saves a JSON report to `reports/runtime_smoke_test.json`.

## Prediction Decision Policy

### Why ML probability alone is not enough

A naive implementation that labels every transaction with probability < threshold as "low-risk legitimate" will produce logically inconsistent outputs when the transaction has obvious red flags.

Example: a TRANSFER that drains the sender's account to zero has `rule_risk_score = 0.65`. Even if the ML model assigns only 8% fraud probability, calling this transaction "low-risk" is wrong.

### Architecture: two separate signals

The `/predict` endpoint computes **two independent signals** and combines them:

| Signal | Source | Description |
|--------|--------|-------------|
| `fraud_probability` | ML model | Learned from training data; captures complex feature interactions |
| `rule_risk_score` | Deterministic rules | Auditable, deterministic; captures known fraud patterns |

The combined risk is `max(fraud_probability, rule_risk_score)`.

### Risk levels

| Combined risk | Level |
|--------------|-------|
| < 0.25 | `low` |
| < 0.55 | `medium` |
| < 0.80 | `high` |
| ≥ 0.80 | `critical` |

### Final decision

The final `decision` field separates automated approval from cases needing human review:

| Decision | When |
|----------|------|
| `allow`  | ML predicts legitimate AND combined risk < 0.55 |
| `review` | ML predicts fraud (combined risk < 0.80) **OR** rule risk ≥ 0.55 **OR** combined risk ≥ 0.55 |
| `block`  | ML predicts fraud **AND** combined risk ≥ 0.80 |

Key design intent: **rule-flagged transactions can be escalated to `review` even when model probability is low.** This prevents the specific failure mode where a suspicious account drain is silently approved because the model happened to assign low probability.

### Rule-based signals (auditable)

Each rule that fires contributes to `rule_risk_score` and adds a human-readable reason:

| Rule / Combination | Weight | Condition |
|--------------------|--------|-----------|
| Already flagged (`isFlaggedFraud=1`) | +0.85 | Upstream system flagged it |
| Risky type base (TRANSFER/CASH_OUT) | +0.10 | Baseline risk for these transaction types |
| Sender drained exactly (w/ risky type) | +0.45 | `newbalanceOrig == 0` and `amount ≈ oldbalanceOrg` |
| Sender drained to zero (w/ risky type) | +0.25 | `newbalanceOrig == 0` only |
| Destination received from zero (w/ risky type) | +0.10 | Potential mule account receiving |
| High amount (overall) | +0.05 | Large transaction |
| Exact drain + High amount (w/ risky type)| +0.15 | Combination: Large exact drain |
| Exact drain + Dest from zero (w/ risky type)| +0.15 | Combination: Exact drain to a mule account |

Rules are capped at 1.0. They are **not** ML explanations — they are straightforward, auditable checks.

### Reason transparency

All `reasons` are clearly labelled:
- ML-threshold-based reasons state the probability and threshold explicitly.
- Rule-based reasons state which rule fired and what it detected.
- No model internals are fabricated or post-hoc rationalised.

## A note on evaluation metrics for fraud detection

> **Accuracy alone is not the primary metric for fraud detection because fraud
> data is highly imbalanced.** In a typical dataset where only ~0.13% of
> transactions are fraudulent, a model that always predicts "legitimate" would
> achieve over 99.8% accuracy while catching zero fraud cases.
>
> **Precision, recall, F1-score, ROC-AUC, and average precision are more
> meaningful.** These metrics directly measure how well the model finds fraud
> (recall) and how often its fraud alerts are correct (precision), which are
> the quantities that matter operationally.

## Dashboard and Error Analysis

The system includes both a Python Streamlit dashboard and a premium **React + TypeScript frontend dashboard** representing an enterprise risk command center.

### 1. React + TypeScript Frontend (Recommended Demo)

The premium portfolio frontend lives in `frontend/` and consumes the FastAPI endpoints (with offline simulated fallback when backend is offline).

#### Backend Setup
Start the FastAPI REST server (default port 8000):
```bash
python -m uvicorn app.main:app --reload --port 8000
```

#### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

### 2. Legacy Streamlit Dashboard

Launch the legacy Streamlit visualization dashboard:
```bash
python -m streamlit run dashboard/streamlit_app.py
```
Or run the convenience script:
```bash
./scripts/run_dashboard.sh
```

---

### 3. Full Demo Run Sheet (Step-by-Step)

Follow these steps to run the complete end-to-end demo locally:

#### Step 1: Run analytical and policy report generators
Generate the data foundation reports from the test set evaluations:
```bash
python -m src.policy_evaluate
python -m src.rule_diagnostics
python -m src.policy_calibrate
python -m src.error_analysis
```

#### Step 2: Start the FastAPI API server
```bash
python -m uvicorn app.main:app --reload --port 8000
```

#### Step 3: Launch the React frontend dashboard
```bash
cd frontend
npm run dev
```
The React frontend will automatically connect to port 8000 and display real-time analytics.


