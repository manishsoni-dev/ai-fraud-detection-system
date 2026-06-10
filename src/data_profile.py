"""Dataset profiling utilities for the AI Fraud Detection System.

Profiles the raw CSV in a memory-efficient, chunked manner and writes a
JSON report suitable for inclusion in version control.

CLI usage
---------
    python -m src.data_profile

This saves ``reports/dataset_profile.json`` and prints a concise summary.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Union

import pandas as pd

from .config import (
    DATA_CHUNK_SIZE,
    DATASET_PROFILE_PATH,
    RAW_DATA_PATH,
    REQUIRED_COLUMNS,
    TARGET_COLUMN,
)


def profile_dataset(
    path: Union[str, Path] = RAW_DATA_PATH,
    chunksize: int = DATA_CHUNK_SIZE,
) -> Dict[str, Any]:
    """Profile the raw CSV in chunks without loading the full file into memory.

    Parameters
    ----------
    path : str or Path
        Path to the raw CSV file.
    chunksize : int
        Number of rows to read per chunk.

    Returns
    -------
    dict
        Profile containing row_count, class_counts, fraud_rate,
        transaction_type_counts, fraud_by_transaction_type,
        is_flagged_fraud_counts, amount_summary, schema, generated_at.

    Raises
    ------
    FileNotFoundError
        If the CSV does not exist at *path*.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Dataset not found at: {p}")

    # -----------------------------------------------------------------------
    # Single pass: accumulate all statistics chunk by chunk
    # -----------------------------------------------------------------------
    row_count: int = 0
    class_counts: Dict[int, int] = {}
    type_counts: Dict[str, int] = {}
    fraud_type_counts: Dict[str, int] = {}
    flagged_counts: Dict[int, int] = {}

    # Running Welford / accumulation for amount stats
    amount_sum: float = 0.0
    amount_min: Optional[float] = None
    amount_max: Optional[float] = None
    fraud_amount_sum: float = 0.0
    fraud_amount_count: int = 0
    legit_amount_sum: float = 0.0
    legit_amount_count: int = 0

    columns_in_file: Optional[list] = None

    for chunk in pd.read_csv(p, chunksize=chunksize, low_memory=False):
        if columns_in_file is None:
            columns_in_file = list(chunk.columns)

        row_count += len(chunk)

        # --- class counts ---
        if TARGET_COLUMN in chunk.columns:
            vc = chunk[TARGET_COLUMN].value_counts(dropna=False).to_dict()
            for k, v in vc.items():
                try:
                    ki = int(k)
                except (ValueError, TypeError):
                    ki = k  # type: ignore[assignment]
                class_counts[ki] = class_counts.get(ki, 0) + int(v)

        # --- transaction type counts ---
        if "type" in chunk.columns:
            tc = chunk["type"].value_counts(dropna=False).to_dict()
            for k, v in tc.items():
                type_counts[str(k)] = type_counts.get(str(k), 0) + int(v)

            # fraud breakdown by type
            if TARGET_COLUMN in chunk.columns:
                fraud_chunk = chunk[chunk[TARGET_COLUMN] == 1]
                if not fraud_chunk.empty:
                    fc = fraud_chunk["type"].value_counts(dropna=False).to_dict()
                    for k, v in fc.items():
                        fraud_type_counts[str(k)] = (
                            fraud_type_counts.get(str(k), 0) + int(v)
                        )

        # --- isFlaggedFraud counts ---
        if "isFlaggedFraud" in chunk.columns:
            flc = chunk["isFlaggedFraud"].value_counts(dropna=False).to_dict()
            for k, v in flc.items():
                try:
                    ki = int(k)
                except (ValueError, TypeError):
                    ki = k  # type: ignore[assignment]
                flagged_counts[ki] = flagged_counts.get(ki, 0) + int(v)

        # --- amount statistics ---
        if "amount" in chunk.columns:
            amounts = pd.to_numeric(chunk["amount"], errors="coerce").dropna()
            if len(amounts) > 0:
                chunk_min = float(amounts.min())
                chunk_max = float(amounts.max())
                amount_min = chunk_min if amount_min is None else min(amount_min, chunk_min)
                amount_max = chunk_max if amount_max is None else max(amount_max, chunk_max)
                amount_sum += float(amounts.sum())

            if TARGET_COLUMN in chunk.columns:
                fraud_amounts = pd.to_numeric(
                    chunk.loc[chunk[TARGET_COLUMN] == 1, "amount"], errors="coerce"
                ).dropna()
                legit_amounts = pd.to_numeric(
                    chunk.loc[chunk[TARGET_COLUMN] == 0, "amount"], errors="coerce"
                ).dropna()
                fraud_amount_sum += float(fraud_amounts.sum())
                fraud_amount_count += len(fraud_amounts)
                legit_amount_sum += float(legit_amounts.sum())
                legit_amount_count += len(legit_amounts)

    # -----------------------------------------------------------------------
    # Derived stats
    # -----------------------------------------------------------------------
    total_fraud = class_counts.get(1, 0)
    total_legit = class_counts.get(0, 0)
    fraud_rate = total_fraud / row_count if row_count > 0 else 0.0
    amount_mean = amount_sum / row_count if row_count > 0 else 0.0
    fraud_mean_amount = (
        fraud_amount_sum / fraud_amount_count if fraud_amount_count > 0 else 0.0
    )
    legit_mean_amount = (
        legit_amount_sum / legit_amount_count if legit_amount_count > 0 else 0.0
    )

    missing_required = sorted(set(REQUIRED_COLUMNS) - set(columns_in_file or []))

    profile: Dict[str, Any] = {
        "row_count": row_count,
        "class_counts": {str(k): v for k, v in class_counts.items()},
        "fraud_rate": round(fraud_rate, 8),
        "transaction_type_counts": type_counts,
        "fraud_by_transaction_type": fraud_type_counts,
        "is_flagged_fraud_counts": {str(k): v for k, v in flagged_counts.items()},
        "amount_summary": {
            "min": amount_min,
            "max": amount_max,
            "mean": round(amount_mean, 4),
            "fraud_mean": round(fraud_mean_amount, 4),
            "legitimate_mean": round(legit_mean_amount, 4),
        },
        "schema": {
            "columns": columns_in_file or [],
            "missing_required_columns": missing_required,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

    return profile


def save_dataset_profile(
    profile: Dict[str, Any],
    path: Union[str, Path] = DATASET_PROFILE_PATH,
) -> None:
    """Write *profile* as JSON to *path*, creating parent dirs as needed."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=2)
    print(f"Dataset profile saved to: {p}")


def _print_summary(profile: Dict[str, Any]) -> None:
    """Print a concise human-readable summary of the profile."""
    row_count = profile.get("row_count", 0)
    fraud_rate = profile.get("fraud_rate", 0.0)
    cc = profile.get("class_counts", {})
    amt = profile.get("amount_summary", {})
    schema = profile.get("schema", {})
    missing = schema.get("missing_required_columns", [])

    print("=" * 55)
    print("  Dataset Profile Summary")
    print("=" * 55)
    print(f"  Total rows       : {row_count:,}")
    print(f"  Fraud (class=1)  : {cc.get('1', 0):,}")
    print(f"  Legit (class=0)  : {cc.get('0', 0):,}")
    print(f"  Fraud rate       : {fraud_rate * 100:.4f}%")
    print(f"  Amount (min/max) : {amt.get('min', 'N/A')} / {amt.get('max', 'N/A')}")
    print(f"  Amount (mean)    : {amt.get('mean', 'N/A')}")
    print(f"  Fraud amt mean   : {amt.get('fraud_mean', 'N/A')}")
    print(f"  Legit amt mean   : {amt.get('legitimate_mean', 'N/A')}")

    tx_types = profile.get("transaction_type_counts", {})
    if tx_types:
        print("  Transaction types:")
        for t, cnt in sorted(tx_types.items(), key=lambda x: -x[1]):
            print(f"    {t:<12}: {cnt:,}")

    fraud_types = profile.get("fraud_by_transaction_type", {})
    if fraud_types:
        print("  Fraud by type:")
        for t, cnt in sorted(fraud_types.items(), key=lambda x: -x[1]):
            print(f"    {t:<12}: {cnt:,}")

    if missing:
        print(f"  ⚠ Missing required columns: {missing}")
    else:
        print("  ✓ All required columns present")

    print(f"  Generated at: {profile.get('generated_at', 'N/A')}")
    print("=" * 55)


def main() -> None:
    """CLI entry point: profile the dataset and save the report."""
    try:
        print(f"Profiling dataset at: {RAW_DATA_PATH}")
        profile = profile_dataset()
        save_dataset_profile(profile)
        _print_summary(profile)
    except FileNotFoundError as exc:
        print(f"Error: {exc}")
        raise SystemExit(1)
    except Exception as exc:
        print(f"Profiling failed: {exc}")
        raise


if __name__ == "__main__":
    main()


__all__ = ["profile_dataset", "save_dataset_profile", "main"]
