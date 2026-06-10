"""Error Analysis for the AI Fraud Detection Risk Engine.

Analyzes missed frauds, false blocks, and false reviews,
producing summaries and extracting examples for operational review.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import pandas as pd
import numpy as np

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
POLICY_EVALUATION_CSV = REPORTS_DIR / "policy_evaluation.csv"
ERROR_ANALYSIS_JSON = REPORTS_DIR / "error_analysis.json"

# Example outputs
MISSED_FRAUDS_CSV = REPORTS_DIR / "missed_frauds.csv"
FALSE_BLOCKS_CSV = REPORTS_DIR / "false_blocks.csv"
FALSE_REVIEWS_CSV = REPORTS_DIR / "false_reviews.csv"


def load_policy_evaluation(path: Path = POLICY_EVALUATION_CSV) -> pd.DataFrame:
    """Load the policy evaluation CSV."""
    if not path.exists():
        raise FileNotFoundError(f"Policy evaluation CSV not found at {path}. Run python -m src.policy_evaluate first.")
    return pd.read_csv(path)


def _summarize_error_group(df_error: pd.DataFrame) -> Dict[str, Any]:
    """Generate a summary dict for a specific category of errors."""
    count = len(df_error)
    if count == 0:
        return {
            "count": 0,
            "average_fraud_probability": 0.0,
            "average_rule_risk_score": 0.0,
            "common_transaction_types": {},
            "common_rule_flags": {},
        }

    avg_prob = float(df_error["fraud_probability"].mean())
    avg_rule = float(df_error["rule_risk_score"].mean())

    # transaction types
    # It might be in 'is_transfer', 'is_cash_out' flags, or not present explicitly.
    # If explicit type isn't there, we reconstruct from flags.
    tx_types = {}
    if "is_transfer" in df_error.columns and "is_cash_out" in df_error.columns:
        transfers = int(df_error["is_transfer"].sum())
        cash_outs = int(df_error["is_cash_out"].sum())
        others = count - (transfers + cash_outs)
        if transfers > 0: tx_types["TRANSFER"] = transfers
        if cash_outs > 0: tx_types["CASH_OUT"] = cash_outs
        if others > 0: tx_types["OTHER"] = others

    # rule flags
    rule_flags = [c for c in df_error.columns if c.startswith("is_") or c in [
        "sender_drained_exact", "sender_drained_to_zero", "destination_zero_to_positive",
        "high_amount", "amount_close_to_oldbalance_org", "amount_equals_oldbalance_org",
        "balance_delta_matches_amount", "destination_delta_matches_amount"
    ]]
    
    flag_counts = {}
    for flag in rule_flags:
        if flag in df_error.columns:
            fc = int(df_error[flag].sum())
            if fc > 0:
                flag_counts[flag] = fc
                
    flag_counts = dict(sorted(flag_counts.items(), key=lambda x: x[1], reverse=True))

    return {
        "count": count,
        "average_fraud_probability": avg_prob,
        "average_rule_risk_score": avg_rule,
        "common_transaction_types": tx_types,
        "common_rule_flags": flag_counts,
    }


def analyze_errors(df: pd.DataFrame) -> Dict[str, Any]:
    """Analyze errors and return a structured report."""
    total_transactions = len(df)
    
    if total_transactions == 0:
        return {}
        
    df_missed = df[(df["true_label"] == 1) & (df["decision"] == "allow")]
    df_false_block = df[(df["true_label"] == 0) & (df["decision"] == "block")]
    df_false_review = df[(df["true_label"] == 0) & (df["decision"] == "review")]

    missed_count = len(df_missed)
    false_block_count = len(df_false_block)
    false_review_count = len(df_false_review)
    total_errors = missed_count + false_block_count + false_review_count

    return {
        "total_errors": total_errors,
        "missed_fraud_count": missed_count,
        "false_block_count": false_block_count,
        "false_review_count": false_review_count,
        "missed_fraud_rate": missed_count / total_transactions if total_transactions else 0.0,
        "false_block_rate": false_block_count / total_transactions if total_transactions else 0.0,
        "false_review_rate": false_review_count / total_transactions if total_transactions else 0.0,
        "missed_fraud_summary": _summarize_error_group(df_missed),
        "false_block_summary": _summarize_error_group(df_false_block),
        "false_review_summary": _summarize_error_group(df_false_review),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def save_error_analysis(report: Dict[str, Any], path: Path = ERROR_ANALYSIS_JSON) -> None:
    """Save the error analysis report."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


def save_error_examples(df: pd.DataFrame, output_dir: Path = REPORTS_DIR) -> None:
    """Extract and save error examples to CSVs, dropping sensitive identifiers if they exist."""
    # We do not include account names (nameOrig, nameDest). If they somehow leaked into this df, we drop them.
    drop_cols = ["nameOrig", "nameDest"]
    safe_df = df.drop(columns=[c for c in drop_cols if c in df.columns])

    df_missed = safe_df[(safe_df["true_label"] == 1) & (safe_df["decision"] == "allow")]
    df_false_block = safe_df[(safe_df["true_label"] == 0) & (safe_df["decision"] == "block")]
    df_false_review = safe_df[(safe_df["true_label"] == 0) & (safe_df["decision"] == "review")]

    output_dir.mkdir(parents=True, exist_ok=True)

    missed_path = output_dir / "missed_frauds.csv"
    false_block_path = output_dir / "false_blocks.csv"
    false_review_path = output_dir / "false_reviews.csv"

    if len(df_missed) > 0:
        df_missed.to_csv(missed_path, index=False)
    elif missed_path.exists():
        missed_path.unlink()

    if len(df_false_block) > 0:
        df_false_block.to_csv(false_block_path, index=False)
    elif false_block_path.exists():
        false_block_path.unlink()

    if len(df_false_review) > 0:
        df_false_review.to_csv(false_review_path, index=False)
    elif false_review_path.exists():
        false_review_path.unlink()


def main() -> None:
    print("=" * 60)
    print("  AI Fraud Detection — Error Analysis")
    print("=" * 60)
    try:
        df = load_policy_evaluation()
        print("Analyzing errors...")
        report = analyze_errors(df)
        save_error_analysis(report)
        save_error_examples(df)
        
        print(f"✓ Error analysis saved to {ERROR_ANALYSIS_JSON}")
        print("\nSummary:")
        print(f"  Total Errors       : {report['total_errors']}")
        print(f"  Missed Frauds      : {report['missed_fraud_count']}")
        print(f"  False Blocks       : {report['false_block_count']}")
        print(f"  False Reviews      : {report['false_review_count']}")
        
    except FileNotFoundError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
