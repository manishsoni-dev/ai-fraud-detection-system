"""Training utilities.

This module implements a leakage-safe training pipeline. It orchestrates
data loading, feature construction, cross-validation, final fitting, and
model persistence. The heavy lifting (preprocessing, sampling, modeling)
is delegated to reusable builders in other modules so that this module
remains focused on orchestration.
"""

from pathlib import Path
import json
from typing import Dict

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split

from .config import (
    MODEL_PATH,
    CV_METRICS_PATH,
    RANDOM_STATE,
    RAW_DATA_PATH,
    TEST_SIZE,
    TARGET_COLUMN,
)
from .config import DUPLICATE_ROW_POLICY
from .data_loader import (
    load_training_data,
    split_features_target,
    should_use_memory_efficient_loading,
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


def train_model() -> Dict[str, Dict[str, float]]:
    """Train the model with leakage-safe cross-validation and save artifacts.

    Steps:
    1. Load data via `load_data()`.
    2. Add domain features with `add_domain_features()`.
    3. Split into train/test with stratification on the target.
    4. Build preprocessor from `X_train` only.
    5. Build imbalanced-learn pipeline (preprocessor + SMOTE + classifier).
    6. Run StratifiedKFold cross-validation on training data and collect metrics.
    7. Fit final pipeline on the whole training set and persist it.

    Returns
    -------
    dict
        Cross-validation metrics mapping metric -> {mean, std}.
    """
    # 1) load training data (memory-efficient when appropriate)
    from .config import TRAIN_SAMPLE_SIZE

    df = load_training_data()
    print(f"Loaded dataset shape (after selecting training columns/sampling): {df.shape}")
    used_efficient = should_use_memory_efficient_loading(Path(RAW_DATA_PATH))
    # report whether the config is enabled and whether the file triggered
    from .config import USE_MEMORY_EFFICIENT_LOADING
    print(f"Memory-efficient loading enabled (config): {USE_MEMORY_EFFICIENT_LOADING}")
    print(f"Memory-efficient loading used for this run: {used_efficient}")

    # report target distribution after sampling
    target_counts = df[TARGET_COLUMN].value_counts()
    target_props = df[TARGET_COLUMN].value_counts(normalize=True)
    print("Target distribution after sampling (counts):")
    print(target_counts.to_dict())
    print("Target distribution after sampling (proportions):")
    print(target_props.to_dict())

    # report duplicate information and policy
    dup_count = int(df.duplicated().sum())
    print(f"Duplicate-looking rows in training data (after selection): {dup_count}")
    print(f"Duplicate handling policy: {DUPLICATE_ROW_POLICY}")
    if DUPLICATE_ROW_POLICY == "drop":
        print("Duplicate policy: 'drop' — duplicates have been removed before training if present.")
    elif DUPLICATE_ROW_POLICY == "warn":
        print("Duplicate policy: 'warn' — duplicates (if any) will not block training.")
    elif DUPLICATE_ROW_POLICY == "ignore":
        print("Duplicate policy: 'ignore' — duplicates are ignored.")
    elif DUPLICATE_ROW_POLICY == "error":
        print("Duplicate policy: 'error' — training would be blocked if duplicates exist.")

    # 2) add domain features
    df_feat = add_domain_features(df)

    # 5) split into features and target
    X_all, y_all = split_features_target(df_feat)
    print(f"Columns used for training: {list(X_all.columns)}")

    # 6) train/test split (stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        X_all, y_all, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y_all
    )

    # 7) build preprocessor using training data only
    preprocessor = build_preprocessor(X_train)

    # 8) build model pipeline
    pipeline = build_model(preprocessor, random_state=RANDOM_STATE)

    # 9) cross-validation on training set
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

    # 10) fit final model on X_train
    pipeline.fit(X_train, y_train)

    # 11) persist model artifact (pipeline + test split + metadata)
    from .config import TRAIN_SAMPLE_SIZE

    artifact = {
        "model": pipeline,
        "X_test": X_test,
        "y_test": y_test,
        "feature_columns": X_train.columns.tolist(),
        "train_sample_size": TRAIN_SAMPLE_SIZE,
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
    }

    _ensure_parent(MODEL_PATH)
    joblib.dump(artifact, MODEL_PATH)
    print(f"Model artifact saved to: {MODEL_PATH}")

    # persist cross-validation metrics
    _ensure_parent(CV_METRICS_PATH)
    with open(CV_METRICS_PATH, "w", encoding="utf8") as fh:
        json.dump(metrics, fh, indent=2)

    return metrics


__all__ = ["train_model"]
