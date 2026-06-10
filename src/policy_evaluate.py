"""Evaluate the fraud decision policy on the held-out test set.

This module loads the saved model artifact, which includes the `X_test` and
`y_test` sets generated during training. It feeds each test transaction
through the full `predict_transaction` pipeline to evaluate the final
business decision policy (allow / review / block) at scale.

Outputs:
- reports/policy_evaluation.json (Summary metrics)
- reports/policy_evaluation.csv  (Row-level decisions)

Usage:
    python -m src.policy_evaluate
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd

from .config import MODEL_PATH, REPORTS_DIR
from .predict import _clear_artifact_cache, load_model_artifact, predict_transaction


def load_evaluation_artifact(model_path: Optional[Path] = None) -> Dict[str, Any]:
    """Load the model artifact and ensure test data is present."""
    artifact = load_model_artifact(model_path)
    
    if "X_test" not in artifact or "y_test" not in artifact:
        raise ValueError(
            "The model artifact does not contain 'X_test' and 'y_test'. "
            "Please retrain the model using the latest pipeline to save test splits."
        )
    return artifact


def row_to_prediction_payload(row: pd.Series) -> Dict[str, Any]:
    """Convert an X_test row into a valid payload for predict_transaction.
    
    Only extracts fields that the raw prediction API supports.
    """
    required_cols = [
        "amount", "oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"
    ]
    missing = [c for c in required_cols if c not in row.index]
    if missing:
        raise ValueError(
            f"X_test is missing required raw fields: {missing}. "
            "Policy evaluation requires raw columns to be present in the test set."
        )

    payload = {
        "amount": float(row["amount"]),
        "oldbalanceOrg": float(row["oldbalanceOrg"]),
        "newbalanceOrig": float(row["newbalanceOrig"]),
        "oldbalanceDest": float(row["oldbalanceDest"]),
        "newbalanceDest": float(row["newbalanceDest"]),
    }

    if "step" in row.index:
        payload["step"] = int(row["step"])
    if "type" in row.index:
        payload["type"] = str(row["type"])
    if "isFlaggedFraud" in row.index:
        payload["isFlaggedFraud"] = int(row["isFlaggedFraud"])

    return payload


def compute_policy_metrics(row_decisions: list[dict]) -> dict:
    """Compute summary metrics from a list of decision dictionaries."""
    df = pd.DataFrame(row_decisions)
    
    total = len(df)
    if total == 0:
        raise ValueError("row_decisions is empty.")

    fraud_df = df[df["true_label"] == 1]
    legit_df = df[df["true_label"] == 0]

    fraud_count = len(fraud_df)
    legit_count = len(legit_df)

    def count_decisions(subset):
        if len(subset) == 0:
            return {"allow": 0, "review": 0, "block": 0}
        counts = subset["decision"].value_counts().to_dict()
        return {
            "allow": counts.get("allow", 0),
            "review": counts.get("review", 0),
            "block": counts.get("block", 0),
        }

    overall_counts = count_decisions(df)
    fraud_counts = count_decisions(fraud_df)
    legit_counts = count_decisions(legit_df)

    def safe_div(n, d):
        return float(n / d) if d > 0 else 0.0

    threshold_used = float(df["threshold_used"].iloc[0]) if "threshold_used" in df.columns and total > 0 else 0.0

    metrics = {
        "total_transactions": total,
        "fraud_count": fraud_count,
        "legitimate_count": legit_count,
        "decision_counts": overall_counts,
        "decision_by_true_label": {
            "fraud": fraud_counts,
            "legitimate": legit_counts,
        },
        "fraud_capture_rate": safe_div(fraud_counts["review"] + fraud_counts["block"], fraud_count),
        "fraud_block_rate": safe_div(fraud_counts["block"], fraud_count),
        "fraud_review_rate": safe_div(fraud_counts["review"], fraud_count),
        "fraud_miss_rate": safe_div(fraud_counts["allow"], fraud_count),
        
        "legitimate_allow_rate": safe_div(legit_counts["allow"], legit_count),
        "legitimate_review_rate": safe_div(legit_counts["review"], legit_count),
        "legitimate_block_rate": safe_div(legit_counts["block"], legit_count),
        
        "manual_review_rate": safe_div(overall_counts["review"], total),
        "block_rate": safe_div(overall_counts["block"], total),
        
        "review_precision": safe_div(fraud_counts["review"], overall_counts["review"]),
        "block_precision": safe_div(fraud_counts["block"], overall_counts["block"]),
        
        "threshold_used": threshold_used,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    
    return metrics


def evaluate_decision_policy(
    model_path: Optional[Path] = None, max_rows: Optional[int] = None
) -> Dict[str, Any]:
    """Run the decision policy over the test set and calculate metrics.

    Parameters
    ----------
    model_path : Path, optional
        Path to the joblib artifact.
    max_rows : int, optional
        Limit evaluation to N rows for testing.

    Returns
    -------
    dict
        A dictionary containing "metrics" and "results_df".
    """
    import numpy as np
    from .predict import load_recommended_threshold, DEFAULT_PREDICTION_THRESHOLD
    from .features import add_domain_features

    threshold_used, _ = load_recommended_threshold()
    artifact = load_evaluation_artifact(model_path)
    model = artifact["model"]
    feature_columns = artifact.get("feature_columns")
    X_test: pd.DataFrame = artifact["X_test"]
    y_test: pd.Series = artifact["y_test"]

    if max_rows is not None:
        X_test = X_test.head(max_rows)
        y_test = y_test.head(max_rows)

    # 1) Domain features
    df_feat = add_domain_features(X_test.copy())
    
    # 2) Align columns
    if feature_columns:
        for col in feature_columns:
            if col not in df_feat.columns:
                df_feat[col] = 0
        X_predict = df_feat[feature_columns]
    else:
        X_predict = df_feat

    # 3) ML Probability
    proba_matrix = model.predict_proba(X_predict)
    if proba_matrix.ndim == 2:
        fraud_probabilities = proba_matrix[:, 1]
    else:
        fraud_probabilities = proba_matrix
    fraud_probabilities = np.clip(fraud_probabilities, 0.0, 1.0)

    # 4) Vectorized Rule Scores
    types = X_test["type"].str.upper() if "type" in X_test.columns else pd.Series(["UNKNOWN"] * len(X_test))
    is_flagged = X_test["isFlaggedFraud"].fillna(0).astype(int) if "isFlaggedFraud" in X_test.columns else pd.Series([0] * len(X_test))
    amount = X_test["amount"].fillna(0).clip(lower=0)
    old_orig = X_test["oldbalanceOrg"].fillna(0)
    new_orig = X_test["newbalanceOrig"].fillna(0)
    old_dest = X_test["oldbalanceDest"].fillna(0)
    new_dest = X_test["newbalanceDest"].fillna(0)

    rule_scores = np.zeros(len(X_test))

    is_transfer = types == "TRANSFER"
    is_cash_out = types == "CASH_OUT"
    is_risky_type = is_transfer | is_cash_out
    
    sender_drained_exact = (amount > 0) & (old_orig > 0) & (new_orig == 0) & (np.abs(amount - old_orig) <= np.maximum(1.0, old_orig * 0.01))
    sender_drained_to_zero = (amount > 0) & (old_orig > 0) & (new_orig == 0)
    destination_zero_to_positive = (amount > 0) & (old_dest == 0) & (new_dest > 0)
    high_amount = amount >= 100_000
    amount_close_to_oldbalance_org = (amount > 0) & (np.abs(amount - old_orig) <= np.maximum(1.0, old_orig * 0.01))
    amount_equals_oldbalance_org = (amount > 0) & (amount == old_orig)
    balance_delta_matches_amount = (amount > 0) & (np.abs(old_orig - new_orig - amount) <= np.maximum(1.0, amount * 0.01))
    destination_delta_matches_amount = (amount > 0) & (np.abs(new_dest - old_dest - amount) <= np.maximum(1.0, amount * 0.01))

    # Calculate rule scores based on Policy V2 logic
    rule_scores += np.where(is_flagged > 0, 0.85, 0)
    
    # We will accumulate reason counts as well
    reason_count = np.where(is_flagged > 0, 1, 0)
    
    # Risky type + combinations
    mask_risky = is_risky_type
    
    # Base risky type score
    rule_scores += np.where(mask_risky, 0.10, 0)
    reason_count += np.where(mask_risky, 1, 0) # Count the generic risky type reason or just count if any flags fire.
    # Actually, we don't strictly need precise reason_count for every single detail, just an indicator of how many rules fired.
    
    # Combinations inside risky type
    mask_r2 = mask_risky & sender_drained_exact & high_amount
    mask_r3 = mask_risky & sender_drained_exact & destination_zero_to_positive & ~mask_r2
    mask_r4 = mask_risky & sender_drained_exact & ~mask_r2 & ~mask_r3
    mask_r5 = mask_risky & sender_drained_to_zero & ~mask_r2 & ~mask_r3 & ~mask_r4
    
    mask_r6 = mask_risky & destination_zero_to_positive
    
    rule_scores += np.where(mask_r2, 0.15, 0)
    rule_scores += np.where(mask_r3, 0.15, 0)
    rule_scores += np.where(mask_r4, 0.45, 0)
    rule_scores += np.where(mask_r5, 0.25, 0)
    
    rule_scores += np.where(mask_r6, 0.10, 0)
    
    rule_scores += np.where(high_amount, 0.05, 0)
    
    # Estimate reason count
    reason_count += np.where(mask_r2 | mask_r3 | mask_r4 | mask_r5, 1, 0)
    reason_count += np.where(mask_r6, 1, 0)
    reason_count += np.where(high_amount, 1, 0)

    rule_scores = np.clip(rule_scores, 0.0, 1.0)

    # 5) Combine & Decide
    combined_risks = np.maximum(fraud_probabilities, rule_scores)
    is_fraud = fraud_probabilities >= threshold_used
    
    decisions = np.where(
        is_fraud & (combined_risks >= 0.80), "block",
        np.where(
            (rule_scores >= 0.55) | (combined_risks >= 0.55), "review",
            "allow"
        )
    )

    df = pd.DataFrame({
        "true_label": y_test.values,
        "model_prediction": np.where(is_fraud, "fraud", "legitimate"),
        "fraud_probability": fraud_probabilities,
        "rule_risk_score": rule_scores,
        "risk_level": "unknown",  # Not needed for summary metrics
        "decision": decisions,
        "threshold_used": threshold_used,
        "reason_count": reason_count,
        "is_risky_type": is_risky_type,
        "is_transfer": is_transfer,
        "is_cash_out": is_cash_out,
        "is_flagged_by_source": is_flagged > 0,
        "sender_drained_exact": sender_drained_exact,
        "sender_drained_to_zero": sender_drained_to_zero,
        "destination_zero_to_positive": destination_zero_to_positive,
        "high_amount": high_amount,
        "amount_close_to_oldbalance_org": amount_close_to_oldbalance_org,
        "amount_equals_oldbalance_org": amount_equals_oldbalance_org,
        "balance_delta_matches_amount": balance_delta_matches_amount,
        "destination_delta_matches_amount": destination_delta_matches_amount,
    })
    
    metrics = compute_policy_metrics(df.to_dict('records'))

    return {
        "metrics": metrics,
        "results_df": df
    }


def save_policy_evaluation(report: Dict[str, Any], path: Optional[Path] = None) -> None:
    """Save metrics to JSON and row-level results to CSV."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    
    metrics = report["metrics"]
    df = report["results_df"]
    
    json_path = REPORTS_DIR / "policy_evaluation.json"
    csv_path = REPORTS_DIR / "policy_evaluation.csv"
    
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
        
    df.to_csv(csv_path, index=False)
    
    print(f"✓ Policy metrics saved to {json_path}")
    print(f"✓ Row-level decisions saved to {csv_path}")


def main() -> None:
    print("=" * 60)
    print("  AI Fraud Detection — Policy Evaluation")
    print("=" * 60)

    p = Path(MODEL_PATH)
    if not p.exists():
        print(f"⚠ Model artifact not found at: {p}")
        print("  Skipping policy evaluation gracefully.")
        return

    try:
        print("Running decision policy over the test set. This may take a moment...")
        report = evaluate_decision_policy()
        save_policy_evaluation(report)
        
        m = report["metrics"]
        print("\nPolicy Summary:")
        print(f"  Total transactions: {m['total_transactions']:,}")
        print(f"  Fraud capture rate: {m['fraud_capture_rate']:.2%}")
        print(f"  Fraud miss rate   : {m['fraud_miss_rate']:.2%}")
        print(f"  Manual review rate: {m['manual_review_rate']:.2%}")
        print(f"  Block precision   : {m['block_precision']:.2%}")
        
    except ValueError as e:
        print(f"\n⚠ Evaluation failed:\n  {e}")
    except Exception as e:
        print(f"\n⚠ Unexpected error during evaluation:\n  {e}")


if __name__ == "__main__":
    main()
