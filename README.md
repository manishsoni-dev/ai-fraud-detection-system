# AI Fraud Detection System

Objective: Scaffold for a professional fraud detection project using Python, scikit-learn, and imbalanced-learn.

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
