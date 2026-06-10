"""Tests for fraud-aware sampling and dataset profiling.

All tests use small in-memory synthetic CSVs written to pytest's tmp_path.
No real dataset is loaded and no model is trained.  Tests are fast (<5 s total).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

import pandas as pd
import pytest

# ---------------------------------------------------------------------------
# Synthetic dataset helpers
# ---------------------------------------------------------------------------

_COLS = [
    "step", "type", "amount",
    "nameOrig", "oldbalanceOrg", "newbalanceOrig",
    "nameDest", "oldbalanceDest", "newbalanceDest",
    "isFraud", "isFlaggedFraud",
]


def _write_synthetic_csv(
    path: Path,
    n_legit: int = 1000,
    n_fraud: int = 50,
    seed: int = 42,
) -> Path:
    """Write a synthetic transaction CSV to *path* and return it."""
    import numpy as np
    rng = np.random.default_rng(seed)

    rows: List[dict] = []
    tx_types = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]

    for i in range(n_legit):
        amt = float(rng.integers(100, 100_000))
        rows.append({
            "step": 1,
            "type": tx_types[i % len(tx_types)],
            "amount": amt,
            "nameOrig": f"C{i:06d}",
            "oldbalanceOrg": amt + 1000.0,
            "newbalanceOrig": 1000.0,
            "nameDest": f"M{i:06d}",
            "oldbalanceDest": 0.0,
            "newbalanceDest": amt,
            "isFraud": 0,
            "isFlaggedFraud": 0,
        })

    for i in range(n_fraud):
        amt = float(rng.integers(50_000, 500_000))
        rows.append({
            "step": 2,
            "type": "TRANSFER",
            "amount": amt,
            "nameOrig": f"C{n_legit + i:06d}",
            "oldbalanceOrg": amt,
            "newbalanceOrig": 0.0,
            "nameDest": f"C{n_legit + i:06d}D",
            "oldbalanceDest": 0.0,
            "newbalanceDest": 0.0,
            "isFraud": 1,
            "isFlaggedFraud": 0,
        })

    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=_COLS)
        writer.writeheader()
        writer.writerows(rows)

    return path


# ---------------------------------------------------------------------------
# Tests: dataset profiling
# ---------------------------------------------------------------------------


class TestProfileDataset:
    def test_profile_returns_dict(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=200, n_fraud=10)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=100)
        assert isinstance(profile, dict)

    def test_profile_row_count(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=200, n_fraud=10)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=100)
        assert profile["row_count"] == 210

    def test_profile_class_counts(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=200, n_fraud=10)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=100)
        assert int(profile["class_counts"].get("0", 0)) == 200
        assert int(profile["class_counts"].get("1", 0)) == 10

    def test_profile_fraud_rate(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=190, n_fraud=10)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=100)
        expected = 10 / 200
        assert abs(profile["fraud_rate"] - expected) < 1e-6

    def test_profile_amount_summary_keys(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=100, n_fraud=5)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=50)
        amt = profile["amount_summary"]
        for key in ("min", "max", "mean", "fraud_mean", "legitimate_mean"):
            assert key in amt, f"Missing key: {key}"

    def test_profile_transaction_type_counts(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=100, n_fraud=10)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=50)
        assert len(profile["transaction_type_counts"]) > 0

    def test_profile_fraud_by_type(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=100, n_fraud=10)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=50)
        # all fraud rows use "TRANSFER"
        assert profile["fraud_by_transaction_type"].get("TRANSFER", 0) == 10

    def test_profile_schema_columns(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=50, n_fraud=5)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=50)
        assert "columns" in profile["schema"]
        assert "isFraud" in profile["schema"]["columns"]

    def test_profile_no_missing_required_columns(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=50, n_fraud=5)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=50)
        assert profile["schema"]["missing_required_columns"] == []

    def test_profile_generated_at_present(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=50, n_fraud=5)
        from src.data_profile import profile_dataset
        profile = profile_dataset(path=csv_path, chunksize=50)
        assert "generated_at" in profile
        assert "T" in profile["generated_at"]  # ISO 8601

    def test_profile_missing_file_raises(self, tmp_path):
        from src.data_profile import profile_dataset
        with pytest.raises(FileNotFoundError):
            profile_dataset(path=tmp_path / "nonexistent.csv")

    def test_save_dataset_profile(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=50, n_fraud=5)
        out_path = tmp_path / "profile.json"
        from src.data_profile import profile_dataset, save_dataset_profile
        profile = profile_dataset(path=csv_path, chunksize=50)
        save_dataset_profile(profile, path=out_path)
        assert out_path.exists()
        loaded = json.loads(out_path.read_text())
        assert loaded["row_count"] == 55


# ---------------------------------------------------------------------------
# Tests: fraud-aware sampling
# ---------------------------------------------------------------------------


class TestFraudAwareSampling:
    def test_returns_dataframe(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=500, n_fraud=50)
        from src.data_loader import fraud_aware_sample_from_csv
        df = fraud_aware_sample_from_csv(
            path=csv_path,
            legit_sample_size=100,
            use_all_fraud_cases=True,
            max_fraud_rows=None,
            random_state=42,
        )
        assert isinstance(df, pd.DataFrame)

    def test_all_fraud_rows_kept(self, tmp_path):
        """With use_all_fraud_cases=True, every fraud row must be in the result."""
        n_fraud = 50
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=500, n_fraud=n_fraud)
        from src.data_loader import fraud_aware_sample_from_csv
        df = fraud_aware_sample_from_csv(
            path=csv_path,
            legit_sample_size=200,
            use_all_fraud_cases=True,
            max_fraud_rows=None,
            random_state=42,
        )
        fraud_count = int((df["isFraud"] == 1).sum())
        assert fraud_count == n_fraud, (
            f"Expected {n_fraud} fraud rows, got {fraud_count}"
        )

    def test_legit_sample_size_respected(self, tmp_path):
        """Legitimate row count must be approximately legit_sample_size."""
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=800, n_fraud=20)
        from src.data_loader import fraud_aware_sample_from_csv
        target_legit = 300
        df = fraud_aware_sample_from_csv(
            path=csv_path,
            legit_sample_size=target_legit,
            use_all_fraud_cases=True,
            max_fraud_rows=None,
            random_state=42,
        )
        legit_count = int((df["isFraud"] == 0).sum())
        # Allow 5% tolerance for probabilistic chunk sampling
        assert legit_count <= target_legit + int(target_legit * 0.05), (
            f"Legit count {legit_count} exceeds target {target_legit} by >5%"
        )
        assert legit_count >= int(target_legit * 0.80), (
            f"Legit count {legit_count} is far below target {target_legit}"
        )

    def test_max_fraud_rows_caps_fraud(self, tmp_path):
        """When use_all_fraud_cases=False, fraud rows are capped at max_fraud_rows."""
        n_fraud = 80
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=500, n_fraud=n_fraud)
        from src.data_loader import fraud_aware_sample_from_csv
        cap = 30
        df = fraud_aware_sample_from_csv(
            path=csv_path,
            legit_sample_size=200,
            use_all_fraud_cases=False,
            max_fraud_rows=cap,
            random_state=42,
        )
        fraud_count = int((df["isFraud"] == 1).sum())
        assert fraud_count <= cap, f"Fraud count {fraud_count} exceeds cap {cap}"

    def test_result_contains_required_columns(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=200, n_fraud=20)
        from src.data_loader import fraud_aware_sample_from_csv
        from src.config import REQUIRED_COLUMNS
        df = fraud_aware_sample_from_csv(
            path=csv_path,
            legit_sample_size=100,
            use_all_fraud_cases=True,
            max_fraud_rows=None,
            random_state=42,
        )
        for col in REQUIRED_COLUMNS:
            assert col in df.columns, f"Missing required column: {col}"

    def test_result_does_not_contain_drop_columns(self, tmp_path):
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=200, n_fraud=20)
        from src.data_loader import fraud_aware_sample_from_csv
        from src.config import DROP_COLUMNS
        df = fraud_aware_sample_from_csv(
            path=csv_path,
            legit_sample_size=100,
            use_all_fraud_cases=True,
            max_fraud_rows=None,
            random_state=42,
        )
        for col in DROP_COLUMNS:
            assert col not in df.columns, f"DROP_COLUMN '{col}' found in result"

    def test_missing_file_raises(self, tmp_path):
        from src.data_loader import fraud_aware_sample_from_csv
        with pytest.raises(FileNotFoundError):
            fraud_aware_sample_from_csv(path=tmp_path / "missing.csv")

    def test_result_is_shuffled(self, tmp_path):
        """Consecutive rows should not all have the same class label."""
        csv_path = _write_synthetic_csv(tmp_path / "tx.csv", n_legit=400, n_fraud=40)
        from src.data_loader import fraud_aware_sample_from_csv
        df = fraud_aware_sample_from_csv(
            path=csv_path,
            legit_sample_size=200,
            use_all_fraud_cases=True,
            max_fraud_rows=None,
            random_state=42,
        )
        labels = df["isFraud"].tolist()
        # After shuffle, the first 100 rows should include both classes
        first_100 = set(labels[:100])
        assert len(first_100) == 2, "Result does not appear to be shuffled"


# ---------------------------------------------------------------------------
# Tests: threshold summary selection logic
# ---------------------------------------------------------------------------


class TestSelectThresholdSummary:
    def _make_df(self) -> pd.DataFrame:
        """Create a plausible threshold-analysis DataFrame for testing."""
        rows = []
        for i, thr in enumerate(range(1, 100)):
            t = thr / 100
            # simulate: as threshold rises, recall falls, precision rises
            recall = max(0.0, 1.0 - t * 0.9)
            precision = min(1.0, 0.3 + t * 0.7)
            f1 = (
                2 * precision * recall / (precision + recall)
                if (precision + recall) > 0 else 0.0
            )
            rows.append({"threshold": t, "precision": precision, "recall": recall, "f1": f1})
        return pd.DataFrame(rows)

    def test_returns_dict(self):
        from src.evaluate import select_threshold_summary
        df = self._make_df()
        result = select_threshold_summary(df)
        assert isinstance(result, dict)

    def test_has_required_keys(self):
        from src.evaluate import select_threshold_summary
        df = self._make_df()
        result = select_threshold_summary(df)
        for key in (
            "best_by_f1",
            "best_recall_at_precision_70",
            "best_recall_at_precision_80",
            "best_precision_at_recall_80",
            "best_precision_at_recall_90",
            "recommended_threshold",
        ):
            assert key in result, f"Missing key: {key}"

    def test_best_by_f1_is_dict(self):
        from src.evaluate import select_threshold_summary
        df = self._make_df()
        result = select_threshold_summary(df)
        bst = result["best_by_f1"]
        assert isinstance(bst, dict)
        assert "threshold" in bst and "f1" in bst

    def test_recommended_threshold_is_float(self):
        from src.evaluate import select_threshold_summary
        df = self._make_df()
        result = select_threshold_summary(df)
        assert isinstance(result["recommended_threshold"], float)

    def test_none_when_criterion_unachievable(self):
        """When no threshold achieves precision>=0.80, the key should be None."""
        from src.evaluate import select_threshold_summary
        # All rows have precision below 0.80
        rows = [
            {"threshold": t / 100, "precision": 0.5, "recall": 0.9, "f1": 0.65}
            for t in range(1, 100)
        ]
        df = pd.DataFrame(rows)
        result = select_threshold_summary(df)
        # best_recall_at_precision_80 should be None because precision never reaches 0.80
        assert result["best_recall_at_precision_80"] is None

    def test_fallback_to_f1_when_no_recall_085(self):
        """Recommended threshold falls back to best F1 when no row achieves recall>=0.85."""
        from src.evaluate import select_threshold_summary
        # All rows have recall < 0.85
        rows = [
            {"threshold": t / 100, "precision": 0.9, "recall": 0.5, "f1": 0.65}
            for t in range(1, 100)
        ]
        df = pd.DataFrame(rows)
        result = select_threshold_summary(df)
        assert "fallback" in result["recommended_source"].lower() or "f1" in result["recommended_source"].lower()
