"""Policy calibration module to search for optimal risk thresholds."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd
import numpy as np

from .config import (
    POLICY_CALIBRATION_CSV_PATH,
    POLICY_CALIBRATION_PATH,
    POLICY_RECOMMENDATION_PATH,
    REPORTS_DIR,
    TARGET_MAX_LEGITIMATE_REVIEW_RATE,
    TARGET_MAX_MANUAL_REVIEW_RATE,
    TARGET_MIN_BLOCK_PRECISION,
    TARGET_MIN_FRAUD_CAPTURE_RATE,
)
from .policy_evaluate import compute_policy_metrics

def load_policy_rows(path: Path = REPORTS_DIR / "policy_evaluation.csv") -> pd.DataFrame:
    """Load the row-level policy evaluation outputs."""
    if not path.exists():
        raise FileNotFoundError(f"Policy evaluation CSV not found at {path}. Run evaluate first.")
    return pd.read_csv(path)

def simulate_policy_from_scores(
    df: pd.DataFrame,
    review_rule_risk_threshold: float,
    review_combined_risk_threshold: float,
    block_combined_risk_threshold: float,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Simulate decisions using explicit thresholds and compute metrics."""
    fraud_prob = df["fraud_probability"].values
    rule_score = df["rule_risk_score"].values
    model_prediction = df["model_prediction"].values
    
    combined_risk = np.maximum(fraud_prob, rule_score)
    is_fraud = model_prediction == "fraud"
    
    decisions = np.where(
        is_fraud & (combined_risk >= block_combined_risk_threshold), "block",
        np.where(
            (rule_score >= review_rule_risk_threshold) | (combined_risk >= review_combined_risk_threshold) | is_fraud, "review",
            "allow"
        )
    )
    
    sim_df = pd.DataFrame({
        "true_label": df["true_label"],
        "decision": decisions,
    })
    
    decisions_list = sim_df.to_dict('records')
    metrics = compute_policy_metrics(decisions_list)
    return decisions_list, metrics

def score_policy(metrics: Dict[str, Any]) -> float:
    """Score a policy based on its metrics. Higher is better."""
    score = 0.0
    
    # Reward
    score += metrics["fraud_capture_rate"] * 100
    score += metrics["block_precision"] * 20
    score += metrics["review_precision"] * 10
    
    # Penalize
    score -= metrics["fraud_miss_rate"] * 1000  # heavy penalty
    score -= metrics["manual_review_rate"] * 50
    score -= metrics["legitimate_review_rate"] * 50
    score -= metrics["legitimate_block_rate"] * 200
    
    return score

def recommend_policy(calibration_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Find the best policy based on business constraints, and identify Pareto options."""
    
    def meets_constraints(res):
        m = res["metrics"]
        return (
            m["fraud_capture_rate"] >= TARGET_MIN_FRAUD_CAPTURE_RATE and
            m["manual_review_rate"] <= TARGET_MAX_MANUAL_REVIEW_RATE and
            m["legitimate_review_rate"] <= TARGET_MAX_LEGITIMATE_REVIEW_RATE and
            m["block_precision"] >= TARGET_MIN_BLOCK_PRECISION
        )

    for res in calibration_results:
        res["meets_constraints"] = meets_constraints(res)

    valid_policies = [r for r in calibration_results if r["meets_constraints"]]
    
    if valid_policies:
        valid_policies.sort(key=lambda x: (
            x["metrics"]["fraud_miss_rate"],
            x["metrics"]["manual_review_rate"],
            -x["metrics"]["block_precision"],
            -x["metrics"]["review_precision"],
        ))
        best = valid_policies[0]
        failures = []
    else:
        calibration_results.sort(key=lambda x: x["score"], reverse=True)
        best = calibration_results[0]
        
        m = best["metrics"]
        failures = []
        if m["fraud_capture_rate"] < TARGET_MIN_FRAUD_CAPTURE_RATE:
            failures.append("TARGET_MIN_FRAUD_CAPTURE_RATE")
        if m["manual_review_rate"] > TARGET_MAX_MANUAL_REVIEW_RATE:
            failures.append("TARGET_MAX_MANUAL_REVIEW_RATE")
        if m["legitimate_review_rate"] > TARGET_MAX_LEGITIMATE_REVIEW_RATE:
            failures.append("TARGET_MAX_LEGITIMATE_REVIEW_RATE")
        if m["block_precision"] < TARGET_MIN_BLOCK_PRECISION:
            failures.append("TARGET_MIN_BLOCK_PRECISION")

    # Calculate Pareto Options
    pareto = {}
    if valid_policies:
        # best_lowest_manual_review_with_capture_98
        p_98 = [p for p in valid_policies if p["metrics"]["fraud_capture_rate"] >= 0.98]
        if p_98:
            p_98.sort(key=lambda x: x["metrics"]["manual_review_rate"])
            pareto["best_lowest_manual_review_with_capture_98"] = p_98[0]["metrics"]
            
        # best_lowest_manual_review_with_capture_95
        p_95 = [p for p in valid_policies if p["metrics"]["fraud_capture_rate"] >= 0.95]
        if p_95:
            p_95.sort(key=lambda x: x["metrics"]["manual_review_rate"])
            pareto["best_lowest_manual_review_with_capture_95"] = p_95[0]["metrics"]

        # best_highest_review_precision
        p_rp = sorted(valid_policies, key=lambda x: x["metrics"]["review_precision"], reverse=True)
        pareto["best_highest_review_precision"] = p_rp[0]["metrics"]
        
        # best_block_precision
        p_bp = sorted(valid_policies, key=lambda x: x["metrics"]["block_precision"], reverse=True)
        pareto["best_block_precision"] = p_bp[0]["metrics"]
        
    # best_overall_score
    p_os = sorted(calibration_results, key=lambda x: x["score"], reverse=True)
    pareto["best_overall_score"] = p_os[0]["metrics"]

    return {
        "recommended_thresholds": {
            "review_rule_risk_threshold": best["review_rule_risk_threshold"],
            "review_combined_risk_threshold": best["review_combined_risk_threshold"],
            "block_combined_risk_threshold": best["block_combined_risk_threshold"],
        },
        "metrics": best["metrics"],
        "meets_constraints": best["meets_constraints"],
        "constraint_failures": failures,
        "pareto_options": pareto,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "explanation": "Policy chosen based on constraint satisfaction and score." if best["meets_constraints"] else "Best compromise policy found."
    }

def run_policy_calibration() -> Dict[str, Any]:
    """Run the calibration sweep and generate a recommendation."""
    df = load_policy_rows()
    
    review_rule_sweeps = [0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90]
    review_combined_sweeps = [0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90]
    block_combined_sweeps = [0.80, 0.85, 0.90, 0.95]

    results = []
    
    print("Running policy calibration sweep...")
    total = len(review_rule_sweeps) * len(review_combined_sweeps) * len(block_combined_sweeps)
    count = 0
    
    for rt in review_rule_sweeps:
        for ct in review_combined_sweeps:
            for bt in block_combined_sweeps:
                _, metrics = simulate_policy_from_scores(df, rt, ct, bt)
                score = score_policy(metrics)
                
                results.append({
                    "review_rule_risk_threshold": rt,
                    "review_combined_risk_threshold": ct,
                    "block_combined_risk_threshold": bt,
                    "score": score,
                    "metrics": metrics
                })
                count += 1
                if count % 20 == 0:
                    print(f"  Simulated {count}/{total} policies...")
                    
    rec = recommend_policy(results)
    
    save_policy_calibration({
        "results": results,
        "recommendation": rec
    })
    
    return rec

def save_policy_calibration(report: Dict[str, Any]) -> None:
    """Save calibration results and recommendation."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    
    results = report["results"]
    rec = report["recommendation"]
    
    with open(POLICY_RECOMMENDATION_PATH, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2)
        
    with open(POLICY_CALIBRATION_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
        
    csv_rows = []
    for r in results:
        m = r["metrics"]
        csv_rows.append({
            "review_rule_risk_threshold": r["review_rule_risk_threshold"],
            "review_combined_risk_threshold": r["review_combined_risk_threshold"],
            "block_combined_risk_threshold": r["block_combined_risk_threshold"],
            "fraud_capture_rate": m["fraud_capture_rate"],
            "fraud_miss_rate": m["fraud_miss_rate"],
            "manual_review_rate": m["manual_review_rate"],
            "legitimate_review_rate": m["legitimate_review_rate"],
            "legitimate_block_rate": m["legitimate_block_rate"],
            "review_precision": m["review_precision"],
            "block_precision": m["block_precision"],
            "block_rate": m["block_rate"],
            "score": r["score"],
            "meets_constraints": r.get("meets_constraints", False)
        })
        
    pd.DataFrame(csv_rows).to_csv(POLICY_CALIBRATION_CSV_PATH, index=False)
    
    print(f"✓ Recommendation saved to {POLICY_RECOMMENDATION_PATH}")
    print(f"✓ Calibration CSV saved to {POLICY_CALIBRATION_CSV_PATH}")

def main() -> None:
    print("=" * 60)
    print("  AI Fraud Detection — Policy Calibration")
    print("=" * 60)
    try:
        rec = run_policy_calibration()
        print("\nPolicy Recommendation:")
        print(json.dumps(rec["recommended_thresholds"], indent=2))
        print(f"Meets constraints: {rec['meets_constraints']}")
        if not rec["meets_constraints"]:
            print(f"Failed constraints: {rec['constraint_failures']}")
    except FileNotFoundError as e:
        print(f"\nError: {e}")

if __name__ == "__main__":
    main()
