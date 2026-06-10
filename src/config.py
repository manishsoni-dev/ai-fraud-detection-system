"""Configuration for ai-fraud-detection-system.

Add project-level constants and configuration here.
"""

import os
from pathlib import Path
from typing import Final, List, Optional


# Base project directory (two levels up from this file)
BASE_DIR: Final[Path] = Path(__file__).resolve().parents[1]

# Data paths
RAW_DATA_PATH: Final[Path] = BASE_DIR / "data" / "raw" / "transactions.csv"
PROCESSED_DATA_DIR: Final[Path] = BASE_DIR / "data" / "processed"

# Model and reports
MODEL_PATH: Final[Path] = BASE_DIR / "models" / "fraud_model.joblib"
REPORTS_DIR: Final[Path] = BASE_DIR / "reports"

# ---------------------------------------------------------------------------
# Deployment / runtime env vars
# ---------------------------------------------------------------------------

# URL to stream-download the model artifact for cloud deployments.
# Leave empty for local dev (the artifact is trained locally).
MODEL_ARTIFACT_URL: Final[Optional[str]] = os.getenv("MODEL_ARTIFACT_URL") or None

# If true, the API startup hook raises RuntimeError when the model is absent.
# Useful in production to fail-fast on misconfigured deployments.
STRICT_MODEL_REQUIRED: Final[bool] = (
    os.getenv("STRICT_MODEL_REQUIRED", "false").lower().strip() == "true"
)

# Comma-separated list of allowed CORS origins.
# Defaults cover common Vite dev-server ports.
_RAW_CORS: str = os.getenv(
    "CORS_ALLOW_ORIGINS",
    "http://localhost:5173,http://localhost:5174,http://localhost:5175,http://localhost:5176",
)
CORS_ALLOW_ORIGINS: Final[List[str]] = [
    origin.strip() for origin in _RAW_CORS.split(",") if origin.strip()
]

# When true the production startup script will generate all analytical reports
# before handing off to uvicorn. Set to false (default) for local dev so startup
# stays instant. Set to true for Render / Railway / Docker demo deployments.
GENERATE_REPORTS_ON_STARTUP: Final[bool] = (
    os.getenv("GENERATE_REPORTS_ON_STARTUP", "false").lower().strip() == "true"
)

METRICS_PATH: Final[Path] = REPORTS_DIR / "metrics.json"
CLASSIFICATION_REPORT_PATH: Final[Path] = REPORTS_DIR / "classification_report.txt"
CONFUSION_MATRIX_PATH: Final[Path] = REPORTS_DIR / "confusion_matrix.png"
CV_METRICS_PATH: Final[Path] = REPORTS_DIR / "cv_metrics.json"

# Evaluation artifacts
EVALUATION_METRICS_PATH: Final[Path] = REPORTS_DIR / "metrics.json"
ROC_CURVE_PATH: Final[Path] = REPORTS_DIR / "roc_curve.png"
PRECISION_RECALL_CURVE_PATH: Final[Path] = REPORTS_DIR / "precision_recall_curve.png"
THRESHOLD_ANALYSIS_PATH: Final[Path] = REPORTS_DIR / "threshold_analysis.csv"
THRESHOLD_SUMMARY_PATH: Final[Path] = REPORTS_DIR / "threshold_summary.json"
DATASET_PROFILE_PATH: Final[Path] = REPORTS_DIR / "dataset_profile.json"

# Modeling constants
TARGET_COLUMN: Final[str] = "isFraud"
RANDOM_STATE: Final[int] = 42
TEST_SIZE: Final[float] = 0.2

# Prediction threshold: probability above this value is classified as fraud.
# Used by the REST API prediction layer as the default decision cutoff.
DEFAULT_PREDICTION_THRESHOLD: Final[float] = 0.5

# Policy calibration defaults
REVIEW_RULE_RISK_THRESHOLD: Final[float] = 0.55
REVIEW_COMBINED_RISK_THRESHOLD: Final[float] = 0.55
BLOCK_COMBINED_RISK_THRESHOLD: Final[float] = 0.80

TARGET_MIN_FRAUD_CAPTURE_RATE: Final[float] = 0.98
TARGET_MAX_MANUAL_REVIEW_RATE: Final[float] = 0.10
TARGET_MAX_LEGITIMATE_REVIEW_RATE: Final[float] = 0.10
TARGET_MIN_BLOCK_PRECISION: Final[float] = 0.95

POLICY_CALIBRATION_PATH: Final[Path] = REPORTS_DIR / "policy_calibration.json"
POLICY_CALIBRATION_CSV_PATH: Final[Path] = REPORTS_DIR / "policy_calibration.csv"
POLICY_RECOMMENDATION_PATH: Final[Path] = REPORTS_DIR / "policy_recommendation.json"

# The four JSON reports that the API report-endpoints serve. If these are
# absent the API returns 404. report_bootstrap.py can regenerate them.
REPORT_BOOTSTRAP_REQUIRED_FILES: Final[List[Path]] = [
    REPORTS_DIR / "policy_evaluation.json",
    REPORTS_DIR / "policy_recommendation.json",
    REPORTS_DIR / "rule_diagnostics.json",
    REPORTS_DIR / "error_analysis.json",
]

# Columns that should be removed prior to preprocessing/training because
# they are high-cardinality identifiers that would explode one-hot encodings
DROP_COLUMNS: Final[list] = [
	"nameOrig",
	"nameDest",
]

# ---------------------------------------------------------------------------
# Sampling strategy
# ---------------------------------------------------------------------------
# SAMPLING_STRATEGY controls how training data is drawn from the raw CSV.
#
# "fraud_aware" (default, recommended):
#   Keeps all fraud rows and samples a controlled number of legitimate rows.
#   This produces a much richer held-out test set for fraud evaluation, because
#   a proportional 100k-row sample would yield only ~129 fraud examples from a
#   dataset with a 0.129% fraud rate.
#
# "proportional" (legacy):
#   Draws a stratified sample of TRAIN_SAMPLE_SIZE rows that mirrors the class
#   distribution of the full dataset. Use when you want to approximate real
#   class ratios exactly (e.g., for production probability calibration).
#
# Raise ValueError for any other value.
SAMPLING_STRATEGY: Final[str] = "fraud_aware"

# When SAMPLING_STRATEGY == "fraud_aware":
USE_ALL_FRAUD_CASES: Final[bool] = True        # include every fraud row from the CSV
LEGIT_SAMPLE_SIZE: Final[int] = 250000         # number of legitimate rows to sample
MAX_FRAUD_ROWS: Final[Optional[int]] = None    # cap on fraud rows (None = no cap)
MIN_TEST_FRAUD_COUNT: Final[int] = 500         # warn if test set has fewer fraud cases

# TRAIN_SAMPLE_SIZE is kept for backward compatibility with the legacy
# "proportional" sampling path.  Set to None to use the full dataset.
TRAIN_SAMPLE_SIZE: Final[int] = 100000

# Memory / IO tuning for large CSVs
USE_MEMORY_EFFICIENT_LOADING: Final[bool] = True
DATA_CHUNK_SIZE: Final[int] = 250000
MEMORY_EFFICIENT_FILE_SIZE_MB: Final[int] = 100
# Attempt dtype optimizations on loaded subsets
OPTIMIZE_DTYPES: Final[bool] = True

# Duplicate row handling policy for post-selection duplicates (after dropping
# identifier columns). Options:
# - "error": raise an error and stop training
# - "warn": print a warning and continue (default)
# - "drop": drop exact duplicate rows and continue
# - "ignore": do nothing
DUPLICATE_ROW_POLICY: Final[str] = "warn"

# Dataset schema expectations
REQUIRED_COLUMNS: Final[list] = [
	"amount",
	"oldbalanceOrg",
	"newbalanceOrig",
	"oldbalanceDest",
	"newbalanceDest",
	"isFraud",
]

OPTIONAL_COLUMNS: Final[list] = [
	"step",
	"type",
	"nameOrig",
	"nameDest",
	"isFlaggedFraud",
]

__all__ = [
	"BASE_DIR",
	"RAW_DATA_PATH",
	"PROCESSED_DATA_DIR",
	"MODEL_PATH",
	"REPORTS_DIR",
	"METRICS_PATH",
	"CLASSIFICATION_REPORT_PATH",
	"CONFUSION_MATRIX_PATH",
	"CV_METRICS_PATH",
	"TARGET_COLUMN",
	"RANDOM_STATE",
	"TEST_SIZE",
	"DEFAULT_PREDICTION_THRESHOLD",
	"REQUIRED_COLUMNS",
	"OPTIONAL_COLUMNS",
	"DROP_COLUMNS",
	"SAMPLING_STRATEGY",
	"USE_ALL_FRAUD_CASES",
	"LEGIT_SAMPLE_SIZE",
	"MAX_FRAUD_ROWS",
	"MIN_TEST_FRAUD_COUNT",
	"TRAIN_SAMPLE_SIZE",
	"USE_MEMORY_EFFICIENT_LOADING",
	"DATA_CHUNK_SIZE",
	"MEMORY_EFFICIENT_FILE_SIZE_MB",
	"OPTIMIZE_DTYPES",
	"DUPLICATE_ROW_POLICY",
	"EVALUATION_METRICS_PATH",
	"ROC_CURVE_PATH",
	"PRECISION_RECALL_CURVE_PATH",
	"THRESHOLD_ANALYSIS_PATH",
	"THRESHOLD_SUMMARY_PATH",
	"DATASET_PROFILE_PATH",
	"REVIEW_RULE_RISK_THRESHOLD",
	"REVIEW_COMBINED_RISK_THRESHOLD",
	"BLOCK_COMBINED_RISK_THRESHOLD",
	"TARGET_MIN_FRAUD_CAPTURE_RATE",
	"TARGET_MAX_MANUAL_REVIEW_RATE",
	"TARGET_MAX_LEGITIMATE_REVIEW_RATE",
	"TARGET_MIN_BLOCK_PRECISION",
	"POLICY_CALIBRATION_PATH",
	"POLICY_CALIBRATION_CSV_PATH",
	"POLICY_RECOMMENDATION_PATH",
	# Deployment
	"MODEL_ARTIFACT_URL",
	"STRICT_MODEL_REQUIRED",
	"CORS_ALLOW_ORIGINS",
	"GENERATE_REPORTS_ON_STARTUP",
	"REPORT_BOOTSTRAP_REQUIRED_FILES",
]
