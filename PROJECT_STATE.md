# Project State

## Current status

- Tests pass locally (unit tests in `tests/`).
- Dataset inspection utility works (`python -m src.inspect_data`).
- Training pipeline works using a safe stratified sample by default (configured in `src/config.py`).
- Model artifact is saved to `models/fraud_model.joblib`.
- Evaluation reports and plots are produced under `reports/`.
- Threshold analysis produces `reports/threshold_analysis.csv`.

## Completed phases

1. Data inspection and validation
2. Safe, leakage-aware feature engineering
3. Memory-efficient data loading and stratified sampling for local development
4. Training with cross-validation and SMOTE
5. Held-out evaluation and threshold tuning

## Active architecture decisions

- `nameOrig` and `nameDest` are dropped prior to preprocessing to avoid feature explosion from one-hot encoding.
- Training uses a stratified sample by default (`TRAIN_SAMPLE_SIZE`) to keep local runs feasible.
- Memory-efficient loading reads CSV in chunks and only loads training columns when the raw file is large.
 - Memory-efficient loading reads CSV in chunks and only loads training columns when the raw file is large.
 - Duplicate-looking rows that can appear after dropping identifier columns are handled according to `DUPLICATE_ROW_POLICY` (default: `warn`).
- Preprocessor is always fitted on `X_train` only to avoid leakage.
- SMOTE and StratifiedKFold cross-validation are kept in the training pipeline.

## Paths

- Raw dataset: `data/raw/transactions.csv`
- Model artifact: `models/fraud_model.joblib`
- Reports directory: `reports/`
  - `cv_metrics.json`
  - `metrics.json`
  - `classification_report.txt`
  - `confusion_matrix.png`
  - `roc_curve.png`
  - `precision_recall_curve.png`
  - `threshold_analysis.csv`

## Commands

- Inspect dataset:

```bash
python -m src.inspect_data
```

- Train and evaluate (safe default sample):

```bash
python main.py
```

- Evaluate only (uses saved artifact):

```bash
python -c "from src.evaluate import evaluate_model; evaluate_model(0.5)"
```

- Run threshold analysis only:

```bash
python -c "from src.evaluate import analyze_thresholds; analyze_thresholds()"
```

## Known limitations

- If `TRAIN_SAMPLE_SIZE` is set to `None` (train on full dataset) and the raw CSV is large, training may still be slow or memory intensive.
- Chunk-wise sampling strategy is deterministic and per-chunk; it is reproducible but not equivalent to a single global random stratified sample.
- `optimize_dtypes()` uses heuristics which may need tuning for specific environments.
 - Duplicate-looking rows after dropping `nameOrig`/`nameDest` are expected; the default policy is to warn but not fail. See `src/config.py` for `DUPLICATE_ROW_POLICY`.

## Next recommended phase

- Add streaming-aware feature engineering to compute aggregated statistics without materializing large intermediate DataFrames.
- Integrate a light-weight datastore or on-disk cache (e.g., parquet files) for faster iterative experiments.
- Add monitoring and model versioning (e.g., MLflow or a simple artifact registry).

*** End of file
