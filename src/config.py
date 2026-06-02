"""Configuration for ai-fraud-detection-system.
 
Add project-level constants and configuration here.
"""

from pathlib import Path
from typing import Final


# Base project directory (two levels up from this file)
BASE_DIR: Final[Path] = Path(__file__).resolve().parents[1]

# Data paths
RAW_DATA_PATH: Final[Path] = BASE_DIR / "data" / "raw" / "transactions.csv"
PROCESSED_DATA_DIR: Final[Path] = BASE_DIR / "data" / "processed"

# Model and reports
MODEL_PATH: Final[Path] = BASE_DIR / "models" / "fraud_model.joblib"
REPORTS_DIR: Final[Path] = BASE_DIR / "reports"
METRICS_PATH: Final[Path] = REPORTS_DIR / "metrics.json"
CLASSIFICATION_REPORT_PATH: Final[Path] = REPORTS_DIR / "classification_report.txt"
CONFUSION_MATRIX_PATH: Final[Path] = REPORTS_DIR / "confusion_matrix.png"
CV_METRICS_PATH: Final[Path] = REPORTS_DIR / "cv_metrics.json"
# Evaluation artifacts
EVALUATION_METRICS_PATH: Final[Path] = REPORTS_DIR / "metrics.json"
ROC_CURVE_PATH: Final[Path] = REPORTS_DIR / "roc_curve.png"
PRECISION_RECALL_CURVE_PATH: Final[Path] = REPORTS_DIR / "precision_recall_curve.png"
THRESHOLD_ANALYSIS_PATH: Final[Path] = REPORTS_DIR / "threshold_analysis.csv"

# Modeling constants
TARGET_COLUMN: Final[str] = "isFraud"
RANDOM_STATE: Final[int] = 42
TEST_SIZE: Final[float] = 0.2

# Columns that should be removed prior to preprocessing/training because
# they are high-cardinality identifiers that would explode one-hot encodings
DROP_COLUMNS: Final[list] = [
	"nameOrig",
	"nameDest",
]

# By default train on a stratified sample of this many rows to keep local
# development fast and predictable. Set to `None` to train on the full dataset.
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
	"TARGET_COLUMN",
	"RANDOM_STATE",
	"TEST_SIZE",
	"REQUIRED_COLUMNS",
	"OPTIONAL_COLUMNS",
	"DROP_COLUMNS",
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
]
