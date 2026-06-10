"""Prediction utilities for the AI Fraud Detection Risk Engine.

Provides a clean, reusable API for single-transaction inference.  The module
loads the trained model artifact produced by ``src.train`` and exposes
functions that can be called from a REST API layer, a notebook, or any other
consumer without coupling them to the training pipeline.

Architecture: ML probability vs. business decision
---------------------------------------------------
The module deliberately separates two concerns:

1. **ML prediction** — the raw fraud probability from the trained model and
   the resulting binary label (``model_prediction``).
2. **Business decision** — a rule-based risk score, a combined risk score,
   and a final human-reviewable decision (``allow`` / ``review`` / ``block``).

This separation prevents the situation where a statistically low model
probability hides obvious rule-based red flags such as an account being
drained to zero through a TRANSFER.

Public API
----------
- ``load_model_artifact(model_path=None)``       -> dict
- ``load_recommended_threshold(default=...)``    -> float
- ``normalize_transaction_input(payload)``       -> pd.DataFrame
- ``calculate_rule_risk_score(payload)``         -> tuple[float, list[str]]
- ``combine_model_and_rule_risk(p, r)``          -> float
- ``risk_score_to_level(score)``                 -> str
- ``make_final_decision(...)``                   -> tuple[str, list[str]]
- ``build_explanation(...)``                     -> list[str]
- ``predict_transaction(payload, threshold=None)`` -> dict
- ``get_model_info()``                           -> dict

Legacy helpers (kept for backward compatibility with existing tests)
--------------------------------------------------------------------
- ``probability_to_risk_level``   (alias of ``risk_score_to_level``)
- ``generate_rule_based_reasons`` (delegates to new functions)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd

from .config import (
    DEFAULT_PREDICTION_THRESHOLD,
    MODEL_PATH,
    THRESHOLD_SUMMARY_PATH,
    POLICY_RECOMMENDATION_PATH,
    REVIEW_RULE_RISK_THRESHOLD,
    REVIEW_COMBINED_RISK_THRESHOLD,
    BLOCK_COMBINED_RISK_THRESHOLD,
)
from .features import add_domain_features

# ---------------------------------------------------------------------------
# Internal cache: the artifact is loaded once and kept in memory.
# ---------------------------------------------------------------------------
_ARTIFACT_CACHE: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# 1. Artifact loading
# ---------------------------------------------------------------------------


def load_model_artifact(model_path: Optional[Path] = None) -> Dict[str, Any]:
    """Load (and cache) the trained model artifact from disk.

    Parameters
    ----------
    model_path : Path, optional
        Explicit path to the joblib artifact.  Defaults to ``MODEL_PATH``
        from ``src.config``.

    Returns
    -------
    dict
        The artifact dict containing at minimum the key ``"model"``.

    Raises
    ------
    FileNotFoundError
        If the artifact file does not exist at the resolved path.
    RuntimeError
        If the loaded object is not a dict or does not contain ``"model"``.
    """
    global _ARTIFACT_CACHE

    if _ARTIFACT_CACHE is not None:
        return _ARTIFACT_CACHE

    path = Path(model_path) if model_path is not None else MODEL_PATH

    if not path.exists():
        raise FileNotFoundError(
            f"Model artifact not found at '{path}'. "
            "Run 'python main.py' to train and save the model first."
        )

    artifact = joblib.load(path)

    if not isinstance(artifact, dict):
        raise RuntimeError(
            f"Expected the artifact at '{path}' to be a dict, got {type(artifact)}"
        )
    if "model" not in artifact:
        raise RuntimeError(
            "Artifact dict is missing the required key 'model'."
        )

    _ARTIFACT_CACHE = artifact
    return _ARTIFACT_CACHE


def _clear_artifact_cache() -> None:
    """Reset the in-memory cache (useful for testing)."""
    global _ARTIFACT_CACHE
    _ARTIFACT_CACHE = None


# ---------------------------------------------------------------------------
# 2. Threshold loading
# ---------------------------------------------------------------------------


def load_recommended_threshold(
    default: float = DEFAULT_PREDICTION_THRESHOLD,
) -> Tuple[float, str]:
    """Load the recommended decision threshold from ``reports/threshold_summary.json``.

    Falls back gracefully when the file is missing or malformed — prediction
    must never crash because of a missing report file.

    Parameters
    ----------
    default : float
        Threshold to use when the summary file is unavailable.

    Returns
    -------
    tuple[float, str]
        ``(threshold, source)`` where *source* is either
        ``"threshold_summary.json"`` or ``"default_config"``.
    """
    try:
        p = Path(THRESHOLD_SUMMARY_PATH)
        if not p.exists():
            return default, "default_config"

        with open(p, encoding="utf-8") as fh:
            summary = json.load(fh)

        thr = summary.get("recommended_threshold")
        if thr is None:
            return default, "default_config"

        thr = float(thr)
        if not (0.0 < thr < 1.0):
            return default, "default_config"

        return thr, "threshold_summary.json"

    except Exception:
        return default, "default_config"


# ---------------------------------------------------------------------------
# 3. Input normalisation
# ---------------------------------------------------------------------------


def normalize_transaction_input(payload: Dict[str, Any]) -> pd.DataFrame:
    """Convert a raw transaction dict into a one-row DataFrame.

    Fills optional columns with sensible defaults when they are absent so
    that the downstream pipeline never receives missing columns that were
    present during training.

    Required keys
    -------------
    amount, oldbalanceOrg, newbalanceOrig, oldbalanceDest, newbalanceDest

    Optional keys (filled with defaults if absent)
    -----------------------------------------------
    step (int, default 0), type (str, default "UNKNOWN"),
    isFlaggedFraud (int, default 0)

    Parameters
    ----------
    payload : dict
        Raw transaction fields from a caller (e.g. an API request).

    Returns
    -------
    pd.DataFrame
        One-row DataFrame ready for feature engineering.

    Raises
    ------
    ValueError
        If any required key is missing from *payload*.
    """
    required_fields = [
        "amount",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
    ]
    missing = [f for f in required_fields if f not in payload]
    if missing:
        raise ValueError(f"Transaction payload is missing required fields: {missing}")

    row: Dict[str, Any] = {
        # required
        "amount": float(payload["amount"]),
        "oldbalanceOrg": float(payload["oldbalanceOrg"]),
        "newbalanceOrig": float(payload["newbalanceOrig"]),
        "oldbalanceDest": float(payload["oldbalanceDest"]),
        "newbalanceDest": float(payload["newbalanceDest"]),
        # optional with defaults
        "step": int(payload.get("step", 0)),
        "type": str(payload.get("type", "UNKNOWN")),
        "isFlaggedFraud": int(payload.get("isFlaggedFraud", 0)),
    }

    return pd.DataFrame([row])


# ---------------------------------------------------------------------------
# 4. Rule-based risk scoring
# ---------------------------------------------------------------------------

def extract_rule_flags(payload: Dict[str, Any]) -> Dict[str, Union[bool, int]]:
    """Extract individual rule flags from a transaction payload."""
    amount = float(payload.get("amount", 0))
    if amount < 0:
        amount = 0.0

    old_orig = float(payload.get("oldbalanceOrg", 0))
    new_orig = float(payload.get("newbalanceOrig", 0))
    old_dest = float(payload.get("oldbalanceDest", 0))
    new_dest = float(payload.get("newbalanceDest", 0))
    tx_type = str(payload.get("type", "UNKNOWN")).upper()
    is_flagged = int(payload.get("isFlaggedFraud", 0))

    is_transfer = tx_type == "TRANSFER"
    is_cash_out = tx_type == "CASH_OUT"
    is_risky_type = is_transfer or is_cash_out

    sender_drained_exact = amount > 0 and old_orig > 0 and new_orig == 0 and abs(amount - old_orig) <= max(1.0, old_orig * 0.01)
    sender_drained_to_zero = amount > 0 and old_orig > 0 and new_orig == 0
    destination_zero_to_positive = amount > 0 and old_dest == 0 and new_dest > 0
    high_amount = amount >= 100_000
    amount_close_to_oldbalance_org = amount > 0 and abs(amount - old_orig) <= max(1.0, old_orig * 0.01)
    amount_equals_oldbalance_org = amount > 0 and amount == old_orig
    balance_delta_matches_amount = amount > 0 and abs(old_orig - new_orig - amount) <= max(1.0, amount * 0.01)
    destination_delta_matches_amount = amount > 0 and abs(new_dest - old_dest - amount) <= max(1.0, amount * 0.01)

    return {
        "is_risky_type": is_risky_type,
        "is_transfer": is_transfer,
        "is_cash_out": is_cash_out,
        "is_flagged_by_source": is_flagged == 1,
        "sender_drained_exact": sender_drained_exact,
        "sender_drained_to_zero": sender_drained_to_zero,
        "destination_zero_to_positive": destination_zero_to_positive,
        "high_amount": high_amount,
        "amount_close_to_oldbalance_org": amount_close_to_oldbalance_org,
        "amount_equals_oldbalance_org": amount_equals_oldbalance_org,
        "balance_delta_matches_amount": balance_delta_matches_amount,
        "destination_delta_matches_amount": destination_delta_matches_amount,
    }


def calculate_rule_risk_score(
    payload: Dict[str, Any],
) -> Tuple[float, List[str], Dict[str, Union[bool, int]]]:
    """Compute a deterministic rule-based risk score in [0, 1].

    Parameters
    ----------
    payload : dict
        Raw transaction fields.

    Returns
    -------
    tuple[float, list[str], dict]
        ``(rule_risk_score, rule_reasons, rule_flags)``
    """
    flags = extract_rule_flags(payload)
    
    score: float = 0.0
    reasons: List[str] = []

    # Policy V2 rules
    if flags["is_flagged_by_source"]:
        score += 0.85
        reasons.append("Transaction was explicitly flagged as suspicious by upstream source.")

    if flags["is_risky_type"]:
        score += 0.10
        
        if flags["sender_drained_exact"]:
            score += 0.45
            reasons.append("Risky transaction type: Sender account drained exactly matching the transaction amount.")
        elif flags["sender_drained_to_zero"]:
            score += 0.25
            reasons.append("Risky transaction type: Sender account balance reduced to zero.")
            
        if flags["destination_zero_to_positive"]:
            score += 0.10
            reasons.append("Risky transaction type: Funds sent to a destination account with a zero opening balance.")
            
        if flags["sender_drained_exact"] and flags["high_amount"]:
            score += 0.15
            reasons.append("Risky transaction type: Sender account drained with exact high amount match.")
            
        if flags["sender_drained_exact"] and flags["destination_zero_to_positive"]:
            score += 0.15
            reasons.append("Risky transaction type: Sender drained to exactly zero, funds sent to new zero-balance destination.")
            
    if flags["high_amount"]:
        score += 0.05

    score = min(score, 1.0)
    return round(score, 6), reasons, flags


# ---------------------------------------------------------------------------
# 5. Combined risk and decision policy
# ---------------------------------------------------------------------------


def combine_model_and_rule_risk(
    fraud_probability: float,
    rule_risk_score: float,
) -> float:
    """Combine ML probability and rule risk into a single combined risk score.

    Uses the *max* of the two scores so that either a high model probability
    *or* high rule risk is sufficient to escalate the risk level.  This
    prevents the common failure mode of rule flags being silenced by a
    statistically low model probability.

    Parameters
    ----------
    fraud_probability : float
        ML model fraud probability in [0, 1].
    rule_risk_score : float
        Rule-based risk score in [0, 1].

    Returns
    -------
    float
        Combined risk score in [0, 1].
    """
    return float(np.clip(max(fraud_probability, rule_risk_score), 0.0, 1.0))


def risk_score_to_level(score: float) -> str:
    """Map a combined risk score to a human-readable risk level.

    Thresholds
    ----------
    < 0.25  -> "low"
    < 0.55  -> "medium"
    < 0.80  -> "high"
    >= 0.80 -> "critical"

    Parameters
    ----------
    score : float
        Risk score in [0, 1].

    Returns
    -------
    str
        One of "low", "medium", "high", or "critical".
    """
    if score < 0.25:
        return "low"
    if score < 0.55:
        return "medium"
    if score < 0.80:
        return "high"
    return "critical"


def make_final_decision(
    model_prediction: str,
    fraud_probability: float,
    rule_risk_score: float,
    combined_risk: float,
    review_rule_risk_threshold: Optional[float] = None,
    review_combined_risk_threshold: Optional[float] = None,
    block_combined_risk_threshold: Optional[float] = None,
) -> Tuple[str, List[str]]:
    """Determine the final business decision from ML and rule signals.

    Decision matrix (evaluated in priority order)
    ----------------------------------------------
    block  — model says fraud AND combined risk >= block_combined_risk_threshold
    review — model says fraud (but combined risk < block_combined_risk_threshold)
    review — rule risk alone >= review_rule_risk_threshold
    review — combined risk >= review_combined_risk_threshold
    allow  — otherwise

    Parameters
    ----------
    model_prediction : str
        ``"fraud"`` or ``"legitimate"``.
    fraud_probability : float
        Raw ML fraud probability.
    rule_risk_score : float
        Rule-based risk score in [0, 1].
    combined_risk : float
        Combined risk score returned by ``combine_model_and_rule_risk``.

    Returns
    -------
    tuple[str, list[str]]
        ``(decision, decision_basis)`` where *decision* is one of
        ``"allow"``, ``"review"``, or ``"block"`` and *decision_basis*
        is a list of machine-readable strings explaining why.
    """
    if review_rule_risk_threshold is None:
        review_rule_risk_threshold = REVIEW_RULE_RISK_THRESHOLD
    if review_combined_risk_threshold is None:
        review_combined_risk_threshold = REVIEW_COMBINED_RISK_THRESHOLD
    if block_combined_risk_threshold is None:
        block_combined_risk_threshold = BLOCK_COMBINED_RISK_THRESHOLD

    basis: List[str] = []

    if model_prediction == "fraud" and combined_risk >= block_combined_risk_threshold:
        basis.append(
            f"ML model classified transaction as fraud (p={fraud_probability:.2%})."
        )
        basis.append(
            f"Combined risk score ({combined_risk:.2f}) meets the block threshold (>={block_combined_risk_threshold:.2f})."
        )
        return "block", basis

    if model_prediction == "fraud":
        basis.append(
            f"ML model classified transaction as fraud (p={fraud_probability:.2%})."
        )
        basis.append(
            f"Combined risk score ({combined_risk:.2f}) is below the block threshold; routing to review."
        )
        return "review", basis

    if rule_risk_score >= review_rule_risk_threshold:
        basis.append(
            f"Rule-based risk score ({rule_risk_score:.2f}) is high (>={review_rule_risk_threshold:.2f}) despite a low ML probability."
        )
        basis.append(
            "Model probability is below the fraud threshold, but rule-based checks indicate manual review."
        )
        return "review", basis

    if combined_risk >= review_combined_risk_threshold:
        basis.append(
            f"Combined risk score ({combined_risk:.2f}) meets the review threshold (>={review_combined_risk_threshold:.2f})."
        )
        return "review", basis

    if rule_risk_score < 0.25:
        basis.append(
            f"ML probability ({fraud_probability:.2%}) is below the fraud threshold and "
            f"rule risk ({rule_risk_score:.2f}) is low. No escalation required."
        )
    elif rule_risk_score < 0.55:
        basis.append(
            f"ML probability ({fraud_probability:.2%}) is below the fraud threshold and "
            f"rule risk ({rule_risk_score:.2f}) is elevated but below review threshold. No escalation required."
        )
    else:
        basis.append(
            f"Rule risk ({rule_risk_score:.2f}) requires review."
        )

    return "allow", basis


# ---------------------------------------------------------------------------
# 6. Explanation builder
# ---------------------------------------------------------------------------


def build_explanation(
    fraud_probability: float,
    threshold: float,
    model_prediction: str,
    rule_reasons: List[str],
    decision: str,
) -> List[str]:
    """Build a unified human-readable explanation list.

    All reasons are clearly labelled as either ML-threshold-based or
    rule-based.  No model internals are fabricated.

    Parameters
    ----------
    fraud_probability : float
        Raw ML fraud probability.
    threshold : float
        Decision threshold used to produce ``model_prediction``.
    model_prediction : str
        ``"fraud"`` or ``"legitimate"``.
    rule_reasons : list[str]
        Reasons from ``calculate_rule_risk_score``.
    decision : str
        Final business decision from ``make_final_decision``.

    Returns
    -------
    list[str]
    """
    explanations: List[str] = []

    # Model context
    if model_prediction == "fraud":
        explanations.append(
            f"ML model fraud probability ({fraud_probability:.1%}) exceeds the "
            f"decision threshold ({threshold:.2f})."
        )
    else:
        explanations.append(
            f"ML model fraud probability ({fraud_probability:.1%}) is below the "
            f"decision threshold ({threshold:.2f})."
        )

    # Rule-based reasons
    explanations.extend(rule_reasons)

    # Decision context
    if decision == "review" and model_prediction == "legitimate" and rule_reasons:
        explanations.append(
            "Model probability is below the fraud threshold, but rule-based "
            "checks indicate this transaction should be reviewed manually."
        )
    elif decision == "block":
        explanations.append(
            "Transaction is blocked: both ML model and rule-based signals indicate high fraud risk."
        )
    elif decision == "allow" and not rule_reasons:
        explanations.append(
            "No rule-based risk signals were detected. Transaction cleared by automated checks."
        )

    return explanations


# ---------------------------------------------------------------------------
# 7. Legacy helpers (backward-compatible with existing tests)
# ---------------------------------------------------------------------------


def probability_to_risk_level(probability: float) -> str:
    """Map a fraud probability to a risk level.

    This is an alias of ``risk_score_to_level`` kept for backward
    compatibility with existing test code.

    Thresholds: <0.25 -> low, <0.55 -> medium, <0.80 -> high, >=0.80 -> critical.
    """
    return risk_score_to_level(probability)


def generate_rule_based_reasons(
    payload: Dict[str, Any],
    probability: float,
) -> List[str]:
    """Generate explanation strings for a prediction (legacy interface).

    Delegates to the new ``calculate_rule_risk_score`` + ``build_explanation``
    functions so that callers which import this symbol continue to work.

    Parameters
    ----------
    payload : dict
        Raw transaction fields.
    probability : float
        The fraud probability returned by the model.

    Returns
    -------
    list[str]
    """
    amount = float(payload.get("amount", 0))
    if amount <= 0:
        return ["Transaction amount is zero or negative — validation error."]

    try:
        _, rule_reasons, _ = calculate_rule_risk_score(payload)
    except Exception:
        rule_reasons = []

    threshold = DEFAULT_PREDICTION_THRESHOLD
    model_prediction = "fraud" if probability >= threshold else "legitimate"
    decision = "review" if model_prediction == "fraud" else "allow"

    return build_explanation(probability, threshold, model_prediction, rule_reasons, decision)


def load_policy_recommendation(defaults: bool = True) -> Dict[str, float]:
    """Load recommended thresholds from policy calibration, or defaults.
    
    Returns
    -------
    dict
        Contains keys:
        - review_rule_risk_threshold
        - review_combined_risk_threshold
        - block_combined_risk_threshold
    """
    import json
    
    thresholds = {
        "review_rule_risk_threshold": REVIEW_RULE_RISK_THRESHOLD,
        "review_combined_risk_threshold": REVIEW_COMBINED_RISK_THRESHOLD,
        "block_combined_risk_threshold": BLOCK_COMBINED_RISK_THRESHOLD,
    }

    if POLICY_RECOMMENDATION_PATH.exists():
        try:
            with open(POLICY_RECOMMENDATION_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "recommended_thresholds" in data:
                rec = data["recommended_thresholds"]
                for k in thresholds:
                    if k in rec and 0.0 <= rec[k] <= 1.0:
                        thresholds[k] = rec[k]
        except Exception:
            # Never crash prediction if recommendation file is missing or invalid
            pass

    return thresholds


# ---------------------------------------------------------------------------
# 8. Main prediction entry point
# ---------------------------------------------------------------------------


def predict_transaction(
    payload: Dict[str, Any],
    threshold: Optional[float] = None,
    policy_thresholds: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Run end-to-end fraud prediction for a single transaction.

    Steps
    -----
    1. Resolve the decision threshold (explicit > summary JSON > config default).
    2. Normalise the raw payload into a one-row DataFrame.
    3. Apply domain feature engineering (``add_domain_features``).
    4. Align columns with those seen during training (fill missing with 0).
    5. Run the trained pipeline's ``predict_proba``.
    6. Apply the threshold to produce a binary ML label.
    7. Calculate rule-based risk score independently of the ML score.
    8. Combine ML and rule risk; determine risk level and final decision.
    9. Build a unified explanation.

    Parameters
    ----------
    payload : dict
        Raw transaction fields.  See ``normalize_transaction_input`` for
        required and optional keys.
    threshold : float, optional
        Decision threshold in [0, 1].  When ``None``, the recommended
        threshold from ``reports/threshold_summary.json`` is used, falling
        back to ``DEFAULT_PREDICTION_THRESHOLD`` from ``src.config``.

    Returns
    -------
    dict with keys:
        model_prediction  : "fraud" | "legitimate"
        fraud_probability : float in [0, 1]
        rule_risk_score   : float in [0, 1]
        risk_level        : "low" | "medium" | "high" | "critical"
        decision          : "allow" | "review" | "block"
        threshold_used    : float
        reasons           : list[str]  — unified ML + rule explanation
        decision_basis    : list[str]  — machine-readable decision justification
    """
    # 1) resolve threshold
    if threshold is not None:
        threshold_used = float(threshold)
        threshold_source = "caller"
    else:
        threshold_used, threshold_source = load_recommended_threshold()

    # Validate threshold range
    if not (0.0 < threshold_used < 1.0):
        threshold_used = DEFAULT_PREDICTION_THRESHOLD
        threshold_source = "default_config"

    # 2) load artifact
    artifact = load_model_artifact()
    model = artifact["model"]
    feature_columns: Optional[List[str]] = artifact.get("feature_columns")

    # 3) normalise input
    df = normalize_transaction_input(payload)

    # 4) add domain features
    df = add_domain_features(df)

    # 5) align columns with training schema if available
    if feature_columns:
        for col in feature_columns:
            if col not in df.columns:
                df[col] = 0
        df = df[feature_columns]

    # 6) get probability for the positive (fraud) class
    proba_matrix = model.predict_proba(df)
    if proba_matrix.ndim == 2:
        fraud_probability = float(proba_matrix[0, 1])
    else:
        fraud_probability = float(proba_matrix[0])

    fraud_probability = float(np.clip(fraud_probability, 0.0, 1.0))

    # 7) ML classification
    is_fraud = fraud_probability >= threshold_used
    model_prediction = "fraud" if is_fraud else "legitimate"

    # 8) rule-based risk
    # We allow amount <= 0 here because the raw PaySim dataset contains legitimate
    # 0.0 amount transactions that must be scored during policy evaluation.
    amount = float(payload.get("amount", 0))

    rule_risk_score, rule_reasons, rule_flags = calculate_rule_risk_score(payload)

    # 9) combined risk, level, decision
    combined_risk = combine_model_and_rule_risk(fraud_probability, rule_risk_score)
    risk_level = risk_score_to_level(combined_risk)
    
    if policy_thresholds is None:
        policy_thresholds = load_policy_recommendation(defaults=True)

    decision, decision_basis = make_final_decision(
        model_prediction, 
        fraud_probability, 
        rule_risk_score, 
        combined_risk,
        review_rule_risk_threshold=policy_thresholds.get("review_rule_risk_threshold"),
        review_combined_risk_threshold=policy_thresholds.get("review_combined_risk_threshold"),
        block_combined_risk_threshold=policy_thresholds.get("block_combined_risk_threshold"),
    )

    # 10) unified explanation
    reasons = build_explanation(
        fraud_probability, threshold_used, model_prediction, rule_reasons, decision
    )

    return {
        "model_prediction": model_prediction,
        "fraud_probability": round(fraud_probability, 6),
        "rule_risk_score": round(rule_risk_score, 6),
        "risk_level": risk_level,
        "decision": decision,
        "threshold_used": threshold_used,
        "reasons": reasons,
        "decision_basis": decision_basis,
        "rule_flags": rule_flags,
    }


# ---------------------------------------------------------------------------
# 9. Model metadata
# ---------------------------------------------------------------------------


def get_model_info() -> Dict[str, Any]:
    """Return metadata from the saved model artifact.

    Returns
    -------
    dict
        Contains: feature_columns, train_sample_size, random_state,
        test_size, model_type, sampling_strategy, trained_at.
        Missing keys are replaced with None.
    """
    artifact = load_model_artifact()
    model = artifact.get("model")
    return {
        "model_type": type(model).__name__ if model is not None else None,
        "feature_columns": artifact.get("feature_columns"),
        "train_sample_size": artifact.get("train_sample_size"),
        "sampling_strategy": artifact.get("sampling_strategy"),
        "train_class_counts": artifact.get("train_class_counts"),
        "test_class_counts": artifact.get("test_class_counts"),
        "random_state": artifact.get("random_state"),
        "test_size": artifact.get("test_size"),
        "trained_at": artifact.get("trained_at"),
    }


__all__ = [
    # artifact loading
    "load_model_artifact",
    "_clear_artifact_cache",
    "load_recommended_threshold",
    # input handling
    "normalize_transaction_input",
    # rule engine
    "extract_rule_flags",
    "calculate_rule_risk_score",
    "combine_model_and_rule_risk",
    "risk_score_to_level",
    "make_final_decision",
    "build_explanation",
    # main entry point
    "predict_transaction",
    # metadata
    "get_model_info",
    # legacy
    "probability_to_risk_level",
    "generate_rule_based_reasons",
]
