"""Training utilities.

This module implements a leakage-safe training pipeline. It orchestrates
data loading, feature construction, cross-validation, final fitting, and
model persistence. The heavy lifting (preprocessing, sampling, modeling)
is delegated to reusable builders in other modules so that this module
remains focused on orchestration.
"""

from datetime import datetime, timezone
from pathlib import Path
import json
from typing import Dict

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split

from .config import (
    CV_METRICS_PATH,
    DUPLICATE_ROW_POLICY,
    LEGIT_SAMPLE_SIZE,
    MAX_FRAUD_ROWS,
    MIN_TEST_FRAUD_COUNT,
    MODEL_PATH,
    RANDOM_STATE,
    RAW_DATA_PATH,
    SAMPLING_STRATEGY,
    TARGET_COLUMN,
    TEST_SIZE,
    TRAIN_SAMPLE_SIZE,
    USE_ALL_FRAUD_CASES,
    USE_MEMORY_EFFICIENT_LOADING,
)
from .data_loader import (
    load_training_data,
    should_use_memory_efficient_loading,
    split_features_target,
)
from .features import add_domain_features, build_preprocessor
from .model import build_model


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _format_cv_results(cv_res: Dict[str, np.ndarray]) -> Dict[str, Dict[str, float]]:
    """Convert scikit-learn cross_validate output into a JSON-serializable dict.

    Returns a dict mapping metric -> {mean: float, std: float}.
    """
    results: Dict[str, Dict[str, float]] = {}
    for k, v in cv_res.items():
        if k.startswith("test_"):
            metric = k.replace("test_", "")
            arr = np.asarray(v)
            results[metric] = {"mean": float(np.mean(arr)), "std": float(np.std(arr))}
    return results


def _class_counts(y: pd.Series) -> Dict[str, int]:
    """Return {class_label: count} as a JSON-serialisable dict."""
    return {str(int(k)): int(v) for k, v in y.value_counts().items()}


def train_model() -> Dict[str, Dict[str, float]]:
    """Train the model with leakage-safe cross-validation and save artifacts.

    Steps
    -----
    1. Load data via ``load_training_data()`` (strategy controlled by config).
    2. Add domain features with ``add_domain_features()``.
    3. Split into train/test with stratification on the target.
    4. Build preprocessor from ``X_train`` only.
    5. Build imbalanced-learn pipeline (preprocessor + SMOTE + classifier).
    6. Run StratifiedKFold cross-validation on training data and collect metrics.
    7. Fit final pipeline on the whole training set and persist it with richer metadata.

    Returns
    -------
    dict
        Cross-validation metrics mapping metric -> {mean, std}.
    """
    # 1) load training data
    df = load_training_data()
    print(f"Loaded dataset shape (after sampling): {df.shape}")

    used_efficient = should_use_memory_efficient_loading(Path(RAW_DATA_PATH))
    print(f"Memory-efficient loading enabled (config): {USE_MEMORY_EFFICIENT_LOADING}")
    print(f"Memory-efficient loading used for this run: {used_efficient}")
    print(f"Sampling strategy: {SAMPLING_STRATEGY}")

    # report target distribution after sampling
    target_counts = df[TARGET_COLUMN].value_counts().sort_index()
    target_props = df[TARGET_COLUMN].value_counts(normalize=True).sort_index()
    print("Target distribution after sampling (counts):")
    for cls, cnt in target_counts.items():
        print(f"  class {int(cls)}: {int(cnt):,}")
    print("Target distribution after sampling (proportions):")
    for cls, prop in target_props.items():
        print(f"  class {int(cls)}: {prop:.4%}")

    # report duplicate information and policy
    dup_count = int(df.duplicated().sum())
    print(f"Duplicate-looking rows in training data (after selection): {dup_count}")
    print(f"Duplicate handling policy: {DUPLICATE_ROW_POLICY}")

    # 2) add domain features
    df_feat = add_domain_features(df)

    # 3) split into features and target
    X_all, y_all = split_features_target(df_feat)
    print(f"Columns used for training: {list(X_all.columns)}")

    # 4) train/test split (stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        X_all, y_all, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y_all
    )

    # Report train/test distributions
    train_class_counts = _class_counts(y_train)
    test_class_counts = _class_counts(y_test)

    print("Train set class distribution:")
    for cls, cnt in sorted(train_class_counts.items()):
        print(f"  class {cls}: {cnt:,}")
    print("Test set class distribution:")
    for cls, cnt in sorted(test_class_counts.items()):
        print(f"  class {cls}: {cnt:,}")

    # Warn if test-set fraud support is too low
    test_fraud_count = int(test_class_counts.get("1", 0))
    if test_fraud_count < MIN_TEST_FRAUD_COUNT:
        print(
            f"WARNING: test set contains only {test_fraud_count} fraud examples "
            f"(threshold: {MIN_TEST_FRAUD_COUNT}). "
            "Evaluation metrics may be unreliable. "
            "Consider increasing LEGIT_SAMPLE_SIZE or switching to fraud_aware sampling."
        )
    else:
        print(f"Test set fraud support: {test_fraud_count:,} rows — sufficient for reliable evaluation.")

    # 5) build preprocessor using training data only
    preprocessor = build_preprocessor(X_train)

    # 6) build model pipeline
    pipeline = build_model(preprocessor, random_state=RANDOM_STATE)

    # 7) cross-validation on training set
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    scoring = ["precision", "recall", "f1", "roc_auc", "average_precision"]

    cv_res = cross_validate(
        pipeline,
        X_train,
        y_train,
        cv=cv,
        scoring=scoring,
        return_train_score=False,
        n_jobs=-1,
    )

    metrics = _format_cv_results(cv_res)
    print("Cross-validation metrics:")
    print(json.dumps(metrics, indent=2))

    # 8) fit final model on full training set
    pipeline.fit(X_train, y_train)

    # 9) persist model artifact with richer metadata
    artifact = {
        # core
        "model": pipeline,
        "X_test": X_test,
        "y_test": y_test,
        "feature_columns": X_train.columns.tolist(),
        # sampling metadata
        "sampling_strategy": SAMPLING_STRATEGY,
        "use_all_fraud_cases": USE_ALL_FRAUD_CASES,
        "legit_sample_size": LEGIT_SAMPLE_SIZE,
        "max_fraud_rows": MAX_FRAUD_ROWS,
        "train_sample_size": TRAIN_SAMPLE_SIZE,  # kept for backward compat
        # class distribution metadata
        "train_class_counts": train_class_counts,
        "test_class_counts": test_class_counts,
        # reproducibility metadata
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "model_type": type(pipeline).__name__,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    _ensure_parent(MODEL_PATH)
    joblib.dump(artifact, MODEL_PATH)
    print(f"Model artifact saved to: {MODEL_PATH}")

    # persist cross-validation metrics
    _ensure_parent(CV_METRICS_PATH)
    with open(CV_METRICS_PATH, "w", encoding="utf8") as fh:
        json.dump(metrics, fh, indent=2)
    print(f"Cross-validation metrics saved to: {CV_METRICS_PATH}")

    return metrics


__all__ = ["train_model"]
