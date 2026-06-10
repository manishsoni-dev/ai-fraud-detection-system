"""Evaluation utilities.

Provides functions to evaluate a trained model artifact on a held-out test
set and to analyze classification thresholds.

Key design choices
------------------
- Accuracy is intentionally excluded as a headline metric because the fraud
  dataset is highly imbalanced.  Precision, recall, F1, ROC-AUC, and average
  precision are the primary indicators.
- Threshold analysis spans 0.01–0.99 in 0.01 steps for finer resolution.
- A threshold_summary.json is saved alongside threshold_analysis.csv with
  pre-computed best-threshold selections for common operating points.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from .config import (
    CLASSIFICATION_REPORT_PATH,
    CONFUSION_MATRIX_PATH,
    EVALUATION_METRICS_PATH,
    MODEL_PATH,
    PRECISION_RECALL_CURVE_PATH,
    ROC_CURVE_PATH,
    THRESHOLD_ANALYSIS_PATH,
    THRESHOLD_SUMMARY_PATH,
)


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _load_artifact() -> Dict:
    artifact = joblib.load(MODEL_PATH)
    if not isinstance(artifact, dict):
        raise RuntimeError("Expected model artifact (dict) saved at MODEL_PATH")
    return artifact


def _get_probabilities(model, X_test) -> np.ndarray:
    """Return fraud probabilities (positive class) from ``model``."""
    try:
        probs = model.predict_proba(X_test)
        if probs.ndim == 2:
            return probs[:, 1]
        return np.asarray(probs)
    except Exception:
        pass

    try:
        scores = model.decision_function(X_test)
        minv, maxv = scores.min(), scores.max()
        if maxv - minv == 0:
            return np.zeros_like(scores)
        return (scores - minv) / (maxv - minv)
    except Exception as exc:
        raise RuntimeError(
            "Model does not provide probabilities or decision scores"
        ) from exc


# ---------------------------------------------------------------------------
# Threshold-summary selection logic (extracted for testability)
# ---------------------------------------------------------------------------


def select_threshold_summary(df: pd.DataFrame) -> Dict:
    """Compute recommended thresholds from a threshold-analysis DataFrame.

    Parameters
    ----------
    df : pd.DataFrame
        Must have columns: threshold, precision, recall, f1.

    Returns
    -------
    dict with keys:
        best_by_f1, best_recall_at_precision_70, best_recall_at_precision_80,
        best_precision_at_recall_80, best_precision_at_recall_90,
        recommended_threshold
    """

    def _row_to_dict(row: pd.Series) -> Dict:
        return {
            "threshold": round(float(row["threshold"]), 4),
            "precision": round(float(row["precision"]), 4),
            "recall": round(float(row["recall"]), 4),
            "f1": round(float(row["f1"]), 4),
        }

    def _best_row(sub: pd.DataFrame, sort_by: str, ascending: bool = False) -> Optional[Dict]:
        if sub.empty:
            return None
        row = sub.sort_values(sort_by, ascending=ascending).iloc[0]
        return _row_to_dict(row)

    # Best by F1
    best_by_f1 = _row_to_dict(df.loc[df["f1"].idxmax()])

    # Best recall where precision >= 70 %
    p70 = df[df["precision"] >= 0.70]
    best_recall_at_p70 = _best_row(p70, "recall")

    # Best recall where precision >= 80 %
    p80 = df[df["precision"] >= 0.80]
    best_recall_at_p80 = _best_row(p80, "recall")

    # Best precision where recall >= 80 %
    r80 = df[df["recall"] >= 0.80]
    best_precision_at_r80 = _best_row(r80, "precision")

    # Best precision where recall >= 90 %
    r90 = df[df["recall"] >= 0.90]
    best_precision_at_r90 = _best_row(r90, "precision")

    # Recommended threshold: recall >= 0.85 with highest precision; fallback to best F1
    r85 = df[df["recall"] >= 0.85]
    if not r85.empty:
        rec_row = r85.sort_values("precision", ascending=False).iloc[0]
        recommended_threshold = float(rec_row["threshold"])
        recommended_source = "recall>=0.85, highest precision"
    else:
        recommended_threshold = best_by_f1["threshold"]
        recommended_source = "best F1 (fallback: no threshold achieves recall>=0.85)"

    return {
        "best_by_f1": best_by_f1,
        "best_recall_at_precision_70": best_recall_at_p70,
        "best_recall_at_precision_80": best_recall_at_p80,
        "best_precision_at_recall_80": best_precision_at_r80,
        "best_precision_at_recall_90": best_precision_at_r90,
        "recommended_threshold": round(recommended_threshold, 4),
        "recommended_source": recommended_source,
    }


# ---------------------------------------------------------------------------
# Main evaluation function
# ---------------------------------------------------------------------------


def evaluate_model(threshold: float = 0.5) -> Dict:
    """Evaluate the saved model artifact at a given decision ``threshold``.

    The function loads the model artifact saved by ``train_model()`` and
    computes a set of evaluation metrics on the held-out ``X_test / y_test``.

    It saves a metrics JSON file, a textual classification report, and plots
    (confusion matrix, ROC curve, precision-recall curve) into the ``reports``
    directory configured by ``src.config``.

    Metrics reported (accuracy intentionally omitted):
    precision, recall, f1, roc_auc, average_precision,
    tn, fp, fn, tp, test_size, fraud_support, legitimate_support,
    fraud_rate_in_test, threshold_used.
    """
    artifact = _load_artifact()
    model = artifact.get("model")
    X_test = artifact.get("X_test")
    y_test = artifact.get("y_test")

    if model is None or X_test is None or y_test is None:
        raise RuntimeError("Model artifact must contain 'model', 'X_test', and 'y_test'")

    y_prob = _get_probabilities(model, X_test)
    y_true = np.asarray(y_test)
    y_pred = (y_prob >= threshold).astype(int)

    # Core metrics
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    roc_auc = float(roc_auc_score(y_true, y_prob))
    avg_precision = float(average_precision_score(y_true, y_prob))

    # Confusion matrix
    cm = confusion_matrix(y_true, y_pred)
    if cm.size == 4:
        tn, fp, fn, tp = cm.ravel()
    else:
        tn = int(cm[0, 0]) if cm.shape == (1, 1) else int(cm[0, 0])
        fp = fn = tp = 0

    # Support stats
    test_size = len(y_true)
    fraud_support = int(y_true.sum())
    legitimate_support = test_size - fraud_support
    fraud_rate_in_test = fraud_support / test_size if test_size > 0 else 0.0

    metrics = {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "roc_auc": roc_auc,
        "average_precision": avg_precision,
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "test_size": test_size,
        "fraud_support": fraud_support,
        "legitimate_support": legitimate_support,
        "fraud_rate_in_test": round(fraud_rate_in_test, 6),
        "threshold_used": threshold,
    }

    # Persist metrics JSON
    _ensure_parent(EVALUATION_METRICS_PATH)
    with open(EVALUATION_METRICS_PATH, "w", encoding="utf8") as fh:
        json.dump(metrics, fh, indent=2)

    # Classification report
    report = classification_report(y_true, y_pred, digits=4)
    _ensure_parent(CLASSIFICATION_REPORT_PATH)
    with open(CLASSIFICATION_REPORT_PATH, "w", encoding="utf8") as fh:
        fh.write(report)

    # Confusion matrix plot
    _ensure_parent(CONFUSION_MATRIX_PATH)
    fig, ax = plt.subplots(figsize=(4, 4))
    ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.set_title(f"Confusion Matrix (threshold={threshold})")
    ax.set_ylabel("Actual")
    ax.set_xlabel("Predicted")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Legit", "Fraud"])
    ax.set_yticklabels(["Legit", "Fraud"])
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, int(cm[i, j]), ha="center", va="center", color="black")
    fig.tight_layout()
    fig.savefig(CONFUSION_MATRIX_PATH)
    plt.close(fig)

    # ROC curve
    _ensure_parent(ROC_CURVE_PATH)
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(fpr, tpr, label=f"ROC (AUC = {roc_auc:.4f})")
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate (Recall)")
    ax.set_title("ROC Curve")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(ROC_CURVE_PATH)
    plt.close(fig)

    # Precision-Recall curve
    _ensure_parent(PRECISION_RECALL_CURVE_PATH)
    prec, rec, _ = precision_recall_curve(y_true, y_prob)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(rec, prec, label=f"AP = {avg_precision:.4f}")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-Recall Curve")
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(PRECISION_RECALL_CURVE_PATH)
    plt.close(fig)

    print(
        f"\nEvaluation at threshold={threshold}:\n"
        f"  Precision        : {precision:.4f}\n"
        f"  Recall           : {recall:.4f}\n"
        f"  F1               : {f1:.4f}\n"
        f"  ROC-AUC          : {roc_auc:.4f}\n"
        f"  Avg Precision    : {avg_precision:.4f}\n"
        f"  Fraud support    : {fraud_support:,} / {test_size:,} "
        f"({fraud_rate_in_test:.2%})\n"
        f"  TP/FP/FN/TN      : {int(tp)}/{int(fp)}/{int(fn)}/{int(tn)}"
    )
    print("Reports saved to:")
    print(f" - metrics         : {EVALUATION_METRICS_PATH}")
    print(f" - classif. report : {CLASSIFICATION_REPORT_PATH}")
    print(f" - confusion matrix: {CONFUSION_MATRIX_PATH}")
    print(f" - ROC curve       : {ROC_CURVE_PATH}")
    print(f" - PR curve        : {PRECISION_RECALL_CURVE_PATH}")

    return metrics


# ---------------------------------------------------------------------------
# Threshold analysis
# ---------------------------------------------------------------------------


def analyze_thresholds() -> pd.DataFrame:
    """Analyze decision thresholds from 0.01 to 0.99 and save reports.

    Saves:
    - ``reports/threshold_analysis.csv`` — per-threshold precision/recall/F1
    - ``reports/threshold_summary.json`` — recommended operating points

    Returns
    -------
    pd.DataFrame
        The full per-threshold results table.
    """
    artifact = _load_artifact()
    model = artifact.get("model")
    X_test = artifact.get("X_test")
    y_test = artifact.get("y_test")

    if model is None or X_test is None or y_test is None:
        raise RuntimeError("Model artifact must contain 'model', 'X_test', and 'y_test'")

    y_prob = _get_probabilities(model, X_test)
    y_true = np.asarray(y_test)

    # Fine-grained sweep: 0.01 to 0.99 in steps of 0.01
    thresholds = np.round(np.arange(0.01, 1.00, 0.01), 4)
    results = []
    for thr in thresholds:
        y_pred = (y_prob >= thr).astype(int)
        prec = float(precision_score(y_true, y_pred, zero_division=0))
        rec = float(recall_score(y_true, y_pred, zero_division=0))
        f1 = float(f1_score(y_true, y_pred, zero_division=0))
        results.append({
            "threshold": float(thr),
            "precision": prec,
            "recall": rec,
            "f1": f1,
        })

    df = pd.DataFrame(results)

    # Save CSV
    _ensure_parent(THRESHOLD_ANALYSIS_PATH)
    df.to_csv(THRESHOLD_ANALYSIS_PATH, index=False)

    # Compute and save threshold summary
    summary = select_threshold_summary(df)
    _ensure_parent(THRESHOLD_SUMMARY_PATH)
    with open(THRESHOLD_SUMMARY_PATH, "w", encoding="utf8") as fh:
        json.dump(summary, fh, indent=2)

    # Print key results
    best = summary["best_by_f1"]
    print(
        f"Best threshold by F1 : {best['threshold']:.2f} "
        f"(F1={best['f1']:.4f}, P={best['precision']:.4f}, R={best['recall']:.4f})"
    )
    rec_thr = summary["recommended_threshold"]
    print(f"Recommended threshold: {rec_thr:.2f} ({summary['recommended_source']})")
    for key in [
        "best_recall_at_precision_70",
        "best_recall_at_precision_80",
        "best_precision_at_recall_80",
        "best_precision_at_recall_90",
    ]:
        val = summary.get(key)
        if val:
            print(
                f"  {key}: threshold={val['threshold']:.2f} "
                f"P={val['precision']:.4f} R={val['recall']:.4f} F1={val['f1']:.4f}"
            )
        else:
            print(f"  {key}: no threshold meets this criterion")

    print(f"Threshold analysis CSV : {THRESHOLD_ANALYSIS_PATH}")
    print(f"Threshold summary JSON : {THRESHOLD_SUMMARY_PATH}")
    return df
