"""Evaluation utilities.

Provides functions to evaluate a trained model artifact on a held-out test
set and to analyze classification thresholds.
"""
from pathlib import Path
import json
from typing import Dict

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    classification_report,
    roc_curve,
    precision_recall_curve,
)

from .config import (
    MODEL_PATH,
    EVALUATION_METRICS_PATH,
    CLASSIFICATION_REPORT_PATH,
    CONFUSION_MATRIX_PATH,
    ROC_CURVE_PATH,
    PRECISION_RECALL_CURVE_PATH,
    THRESHOLD_ANALYSIS_PATH,
)


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _load_artifact() -> Dict:
    artifact = joblib.load(MODEL_PATH)
    if not isinstance(artifact, dict):
        raise RuntimeError("Expected model artifact (dict) saved at MODEL_PATH")
    return artifact


def evaluate_model(threshold: float = 0.5) -> Dict[str, float]:
    """Evaluate the saved model artifact at a given decision `threshold`.

    The function will load the model artifact saved by `train_model()` and
    compute a set of evaluation metrics on the held-out `X_test` / `y_test`.

    It saves a metrics JSON file, a textual classification report, and plots
    (confusion matrix, ROC curve, precision-recall curve) into the `reports`
    directory configured by `src.config`.
    """
    artifact = _load_artifact()
    model = artifact.get("model")
    X_test = artifact.get("X_test")
    y_test = artifact.get("y_test")

    if model is None or X_test is None or y_test is None:
        raise RuntimeError("Model artifact must contain 'model', 'X_test', and 'y_test'")

    # probabilities for the positive class
    try:
        probs = model.predict_proba(X_test)
        if probs.ndim == 2:
            y_prob = probs[:, 1]
        else:
            # fallback: if predict_proba returns a 1-d array
            y_prob = np.asarray(probs)
    except Exception:
        # fall back to decision_function if predict_proba isn't available
        try:
            scores = model.decision_function(X_test)
            # scale scores to [0,1]
            minv, maxv = scores.min(), scores.max()
            if maxv - minv == 0:
                y_prob = np.zeros_like(scores)
            else:
                y_prob = (scores - minv) / (maxv - minv)
        except Exception as exc:
            raise RuntimeError("Model does not provide probabilities or decision scores") from exc

    y_true = np.asarray(y_test)
    y_pred = (y_prob >= threshold).astype(int)

    # compute metrics
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    roc_auc = float(roc_auc_score(y_true, y_prob))
    avg_precision = float(average_precision_score(y_true, y_prob))

    # confusion matrix
    cm = confusion_matrix(y_true, y_pred)
    if cm.size == 4:
        tn, fp, fn, tp = cm.ravel()
    else:
        # handle edge cases where a class is missing
        tn = int(cm[0, 0]) if cm.shape == (1, 1) else int(cm[0, 0])
        fp = fn = tp = 0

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
    }

    # persist metrics JSON
    _ensure_parent(EVALUATION_METRICS_PATH)
    with open(EVALUATION_METRICS_PATH, "w", encoding="utf8") as fh:
        json.dump(metrics, fh, indent=2)

    # classification report
    report = classification_report(y_true, y_pred, digits=4)
    _ensure_parent(CLASSIFICATION_REPORT_PATH)
    with open(CLASSIFICATION_REPORT_PATH, "w", encoding="utf8") as fh:
        fh.write(report)

    # confusion matrix plot
    _ensure_parent(CONFUSION_MATRIX_PATH)
    fig, ax = plt.subplots(figsize=(4, 4))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.set_title("Confusion Matrix")
    ax.set_ylabel("Actual")
    ax.set_xlabel("Predicted")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["0", "1"])
    ax.set_yticklabels(["0", "1"])

    # annotate cells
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
    ax.set_ylabel("True Positive Rate")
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

    print("Evaluation metrics saved to:")
    print(f" - metrics: {EVALUATION_METRICS_PATH}")
    print(f" - classification report: {CLASSIFICATION_REPORT_PATH}")
    print(f" - confusion matrix plot: {CONFUSION_MATRIX_PATH}")
    print(f" - ROC curve: {ROC_CURVE_PATH}")
    print(f" - precision-recall curve: {PRECISION_RECALL_CURVE_PATH}")

    return metrics


def analyze_thresholds() -> pd.DataFrame:
    """Analyze a range of decision thresholds and save the results.

    Tests thresholds from 0.05 to 0.95 (inclusive) in steps of 0.05 and computes
    precision, recall, and F1 for each threshold. Results are saved to
    `THRESHOLD_ANALYSIS_PATH` and the best thresholds are printed.
    """
    artifact = _load_artifact()
    model = artifact.get("model")
    X_test = artifact.get("X_test")
    y_test = artifact.get("y_test")

    if model is None or X_test is None or y_test is None:
        raise RuntimeError("Model artifact must contain 'model', 'X_test', and 'y_test'")

    try:
        probs = model.predict_proba(X_test)
        if probs.ndim == 2:
            y_prob = probs[:, 1]
        else:
            y_prob = np.asarray(probs)
    except Exception:
        try:
            scores = model.decision_function(X_test)
            minv, maxv = scores.min(), scores.max()
            if maxv - minv == 0:
                y_prob = np.zeros_like(scores)
            else:
                y_prob = (scores - minv) / (maxv - minv)
        except Exception as exc:
            raise RuntimeError("Model does not provide probabilities or decision scores") from exc

    thresholds = np.arange(0.05, 0.95 + 1e-8, 0.05)
    results = []
    y_true = np.asarray(y_test)
    for thr in thresholds:
        y_pred = (y_prob >= thr).astype(int)
        prec = precision_score(y_true, y_pred, zero_division=0)
        rec = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        results.append({"threshold": float(thr), "precision": float(prec), "recall": float(rec), "f1": float(f1)})

    df = pd.DataFrame(results)

    _ensure_parent(THRESHOLD_ANALYSIS_PATH)
    df.to_csv(THRESHOLD_ANALYSIS_PATH, index=False)

    # best by F1
    best_f1_row = df.loc[df["f1"].idxmax()]
    print(f"Best threshold by F1: {best_f1_row['threshold']:.2f} (F1={best_f1_row['f1']:.4f})")

    # best threshold prioritizing recall while keeping precision reasonable
    candidates = df[df["recall"] >= 0.90]
    if candidates.empty:
        candidates = df[df["recall"] >= 0.80]
        fallback_used = "recall>=0.80"
    else:
        fallback_used = "recall>=0.90"

    if not candidates.empty:
        best_candidate = candidates.sort_values(by="precision", ascending=False).iloc[0]
        print(f"Best threshold prioritizing recall ({fallback_used}): {best_candidate['threshold']:.2f} (recall={best_candidate['recall']:.4f}, precision={best_candidate['precision']:.4f})")
    else:
        print("No threshold meets recall-based criteria; consider inspecting threshold_analysis.csv")

    print(f"Threshold analysis saved to: {THRESHOLD_ANALYSIS_PATH}")
    return df
