"""Dataset inspection utilities and CLI.

Run with: `python -m src.inspect_data` to print a quick dataset summary.
"""

from typing import Dict, Any

import pandas as pd

from .data_loader import load_data, should_use_memory_efficient_loading
from .config import (
    TARGET_COLUMN,
    RAW_DATA_PATH,
    MEMORY_EFFICIENT_FILE_SIZE_MB,
    USE_MEMORY_EFFICIENT_LOADING,
    DUPLICATE_ROW_POLICY,
)
from pathlib import Path


def inspect_dataset() -> Dict[str, Any]:
    """Load the dataset and return a summary dictionary.

    The function prints several diagnostics and also returns a dict for
    programmatic consumption.
    """
    X, y = load_data()
    if not isinstance(X, pd.DataFrame):
        raise TypeError("load_data() must return a DataFrame for X")

    df = X.copy()
    df[TARGET_COLUMN] = pd.Series(y).values

    summary: Dict[str, Any] = {}
    summary["shape"] = df.shape
    summary["columns"] = list(df.columns)
    summary["dtypes"] = {col: str(dtype) for col, dtype in df.dtypes.items()}
    summary["missing_counts"] = df.isnull().sum().to_dict()

    # target distribution
    target_counts = df[TARGET_COLUMN].value_counts(dropna=False).to_dict()
    summary["target_distribution"] = {int(k): int(v) for k, v in target_counts.items()}

    total = len(df)
    fraud_count = int(summary["target_distribution"].get(1, 0))
    summary["fraud_rate_percent"] = float(100.0 * fraud_count / total) if total > 0 else 0.0

    # duplicated rows
    summary["duplicated_rows"] = int(df.duplicated().sum())

    # print human-readable
    print(f"Dataset shape: {summary['shape']}")
    print(f"Columns ({len(summary['columns'])}): {summary['columns']}")
    print("Data types:")
    for col, dt in summary["dtypes"].items():
        print(f" - {col}: {dt}")
    print("Missing values:")
    for col, cnt in summary["missing_counts"].items():
        print(f" - {col}: {cnt}")
    print("Target distribution:")
    for cls, cnt in summary["target_distribution"].items():
        print(f" - {cls}: {cnt}")
    print(f"Fraud rate: {summary['fraud_rate_percent']:.2f}%")
    print(f"Duplicated rows: {summary['duplicated_rows']}")

    # file size information
    p = Path(RAW_DATA_PATH)
    try:
        size_mb = p.stat().st_size / (1024 * 1024)
        print(f"Raw CSV file size: {size_mb:.2f} MB")
        if USE_MEMORY_EFFICIENT_LOADING and size_mb > MEMORY_EFFICIENT_FILE_SIZE_MB:
            print("Warning: dataset is large; training will use memory-efficient loading.")
        print(f"Configured duplicate-row policy: {DUPLICATE_ROW_POLICY}")
        print("Note: duplicate-looking rows may appear after dropping high-cardinality identifier columns (nameOrig/nameDest). The policy above controls how training handles them.")
    except Exception:
        print("Could not determine raw CSV file size")

    return summary


if __name__ == "__main__":
    try:
        inspect_dataset()
    except Exception as exc:
        print(f"Dataset inspection failed: {exc}")
        raise
