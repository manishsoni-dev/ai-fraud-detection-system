"""Rule Diagnostics for Policy V2.

Analyzes false reviews and rule flag precision using reports/policy_evaluation.csv.
"""

import json
from pathlib import Path
from typing import Dict, Any, List

import pandas as pd

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
EVALUATION_CSV_PATH = REPORTS_DIR / "policy_evaluation.csv"
DIAGNOSTICS_JSON_PATH = REPORTS_DIR / "rule_diagnostics.json"
DIAGNOSTICS_CSV_PATH = REPORTS_DIR / "rule_diagnostics.csv"


def load_policy_evaluation(path: Path = EVALUATION_CSV_PATH) -> pd.DataFrame:
    """Load the policy evaluation CSV."""
    if not path.exists():
        raise FileNotFoundError(f"Policy evaluation CSV not found at {path}. Run python -m src.policy_evaluate first.")
    return pd.read_csv(path)


def summarize_review_drivers(df: pd.DataFrame) -> Dict[str, Any]:
    """Summarize the overall drivers of manual reviews."""
    total_reviews = len(df[df["decision"] == "review"])
    fraud_reviews = len(df[(df["decision"] == "review") & (df["true_label"] == 1)])
    legitimate_reviews = len(df[(df["decision"] == "review") & (df["true_label"] == 0)])
    
    review_precision = fraud_reviews / total_reviews if total_reviews > 0 else 0.0

    false_review_df = df[(df["decision"] == "review") & (df["true_label"] == 0)]
    false_review_count = len(false_review_df)

    rule_flags = [c for c in df.columns if c.startswith("is_") or c in [
        "sender_drained_exact", "sender_drained_to_zero", "destination_zero_to_positive",
        "high_amount", "amount_close_to_oldbalance_org", "amount_equals_oldbalance_org",
        "balance_delta_matches_amount", "destination_delta_matches_amount"
    ]]

    top_false_review_rule_flags = {}
    if false_review_count > 0:
        for flag in rule_flags:
            if flag in false_review_df.columns:
                count = false_review_df[flag].sum()
                if count > 0:
                    top_false_review_rule_flags[flag] = int(count)

    top_false_review_rule_flags = dict(sorted(top_false_review_rule_flags.items(), key=lambda item: item[1], reverse=True))

    return {
        "total_reviews": total_reviews,
        "fraud_reviews": fraud_reviews,
        "legitimate_reviews": legitimate_reviews,
        "review_precision": review_precision,
        "false_review_count": false_review_count,
        "top_false_review_rule_flags": top_false_review_rule_flags,
    }


def summarize_false_reviews(df: pd.DataFrame) -> Dict[str, Any]:
    """Summarize false reviews by transaction type."""
    # Assuming 'is_transfer', 'is_cash_out' are flags. If we had raw types, we would group by it.
    # Reconstruct type if possible, otherwise use flags.
    # To keep it simple, we group by a synthetic 'type' column.
    if "is_transfer" in df.columns and "is_cash_out" in df.columns:
        df["synth_type"] = "OTHER"
        df.loc[df["is_transfer"] == True, "synth_type"] = "TRANSFER"
        df.loc[df["is_cash_out"] == True, "synth_type"] = "CASH_OUT"
    else:
        df["synth_type"] = "UNKNOWN"

    decision_counts_by_transaction_type = df.groupby(["synth_type", "decision"]).size().unstack(fill_value=0).to_dict(orient="index")
    
    review_rate_by_transaction_type = {}
    fraud_capture_by_transaction_type = {}
    
    for t in df["synth_type"].unique():
        t_df = df[df["synth_type"] == t]
        reviews = len(t_df[t_df["decision"] == "review"])
        total = len(t_df)
        review_rate_by_transaction_type[t] = reviews / total if total > 0 else 0.0
        
        frauds = len(t_df[t_df["true_label"] == 1])
        caught_frauds = len(t_df[(t_df["true_label"] == 1) & (t_df["decision"].isin(["review", "block"]))])
        fraud_capture_by_transaction_type[t] = caught_frauds / frauds if frauds > 0 else 0.0

    return {
        "decision_counts_by_transaction_type": decision_counts_by_transaction_type,
        "review_rate_by_transaction_type": review_rate_by_transaction_type,
        "fraud_capture_by_transaction_type": fraud_capture_by_transaction_type,
    }


def summarize_rule_precision(df: pd.DataFrame) -> Dict[str, Any]:
    """Calculate precision for each rule flag and score bins."""
    rule_flags = [c for c in df.columns if c.startswith("is_") or c in [
        "sender_drained_exact", "sender_drained_to_zero", "destination_zero_to_positive",
        "high_amount", "amount_close_to_oldbalance_org", "amount_equals_oldbalance_org",
        "balance_delta_matches_amount", "destination_delta_matches_amount"
    ]]

    rule_flag_precision = {}
    for flag in rule_flags:
        if flag in df.columns:
            flag_df = df[df[flag] == True]
            total_flagged = len(flag_df)
            fraud_flagged = len(flag_df[flag_df["true_label"] == 1])
            legitimate_flagged = total_flagged - fraud_flagged
            precision = fraud_flagged / total_flagged if total_flagged > 0 else 0.0
            
            rule_flag_precision[flag] = {
                "total_flagged": total_flagged,
                "fraud_flagged": fraud_flagged,
                "legitimate_flagged": legitimate_flagged,
                "precision": precision,
            }

    # Score bins
    bins = [(0.00, 0.25), (0.25, 0.55), (0.55, 0.80), (0.80, 1.00)]
    rule_score_bins = {}
    
    for lower, upper in bins:
        bin_name = f"{lower:.2f}-{upper:.2f}"
        if upper == 1.00:
            bin_df = df[(df["rule_risk_score"] >= lower) & (df["rule_risk_score"] <= upper)]
        else:
            bin_df = df[(df["rule_risk_score"] >= lower) & (df["rule_risk_score"] < upper)]
            
        total = len(bin_df)
        fraud = len(bin_df[bin_df["true_label"] == 1])
        legitimate = total - fraud
        fraud_rate = fraud / total if total > 0 else 0.0
        reviews = len(bin_df[bin_df["decision"] == "review"])
        review_rate = reviews / total if total > 0 else 0.0
        
        rule_score_bins[bin_name] = {
            "total": total,
            "fraud": fraud,
            "legitimate": legitimate,
            "fraud_rate": fraud_rate,
            "review_rate": review_rate,
        }

    return {
        "rule_flag_precision": rule_flag_precision,
        "rule_score_bins": rule_score_bins,
    }


def save_rule_diagnostics(report: Dict[str, Any]) -> None:
    """Save diagnostics report to JSON."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(DIAGNOSTICS_JSON_PATH, "w") as f:
        json.dump(report, f, indent=2)
    print(f"✓ Diagnostics saved to {DIAGNOSTICS_JSON_PATH}")


def main() -> None:
    print("============================================================")
    print("  AI Fraud Detection — Rule Diagnostics")
    print("============================================================")
    print("Analyzing false reviews and rule drivers...")
    
    df = load_policy_evaluation()
    
    report = {}
    report.update(summarize_review_drivers(df))
    report.update(summarize_false_reviews(df))
    report.update(summarize_rule_precision(df))
    
    save_rule_diagnostics(report)
    
    # Save a small subset to CSV just to have DIAGNOSTICS_CSV_PATH fulfilled if needed
    # (The requirement asked for rule_diagnostics.csv as well. We can dump rule flag precision to it)
    flag_precision_df = pd.DataFrame.from_dict(report["rule_flag_precision"], orient="index")
    flag_precision_df.index.name = "rule_flag"
    flag_precision_df.reset_index(inplace=True)
    flag_precision_df.to_csv(DIAGNOSTICS_CSV_PATH, index=False)
    print(f"✓ Diagnostics CSV saved to {DIAGNOSTICS_CSV_PATH}")

    print("\nSummary:")
    print(f"  Total Reviews      : {report['total_reviews']}")
    print(f"  False Reviews      : {report['false_review_count']}")
    print(f"  Review Precision   : {report['review_precision']:.2%}")


if __name__ == "__main__":
    main()
