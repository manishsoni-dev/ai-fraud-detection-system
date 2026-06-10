"""Runtime smoke test for the prediction layer.

Loads a sample of real transactions from ``data/raw/transactions.csv`` (if
available), runs ``predict_transaction()`` on at least one real fraud and one
real legitimate transaction, prints a summary, and saves a JSON report to
``reports/runtime_smoke_test.json``.

If the raw dataset is missing the script prints a clear message and exits
gracefully without failure.

Usage
-----
    python -m src.runtime_smoke_test
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from .config import RAW_DATA_PATH, REPORTS_DIR, TARGET_COLUMN
from .predict import predict_transaction, _clear_artifact_cache

SMOKE_REPORT_PATH = REPORTS_DIR / "runtime_smoke_test.json"

# How many rows to sample from each class
N_FRAUD_SAMPLES = 3
N_LEGIT_SAMPLES = 3


def _load_samples() -> Optional[pd.DataFrame]:
    """Load a tiny balanced sample from the raw CSV.

    Returns None when the CSV is missing.  Reads only the first
    DATA_CHUNK_SIZE rows to keep the smoke test fast.
    """
    p = Path(RAW_DATA_PATH)
    if not p.exists():
        return None

    # Read enough rows to find fraud examples (fraud rate ~0.13% so ~1M rows
    # guarantees ~1300 fraud rows). We keep it to 1M for speed.
    df = pd.read_csv(p, nrows=1_000_000)
    fraud = df[df[TARGET_COLUMN] == 1]
    legit = df[df[TARGET_COLUMN] == 0]

    if fraud.empty:
        # Try the full file
        df_full = pd.read_csv(p)
        fraud = df_full[df_full[TARGET_COLUMN] == 1]
        legit = df_full[df_full[TARGET_COLUMN] == 0]

    fraud_sample = fraud.sample(
        n=min(N_FRAUD_SAMPLES, len(fraud)), random_state=42
    )
    legit_sample = legit.sample(
        n=min(N_LEGIT_SAMPLES, len(legit)), random_state=42
    )
    return pd.concat([fraud_sample, legit_sample], ignore_index=True)


def _row_to_payload(row: pd.Series) -> Dict[str, Any]:
    """Convert a DataFrame row to a prediction payload dict."""
    return {
        "amount": float(row.get("amount", 0)),
        "oldbalanceOrg": float(row.get("oldbalanceOrg", 0)),
        "newbalanceOrig": float(row.get("newbalanceOrig", 0)),
        "oldbalanceDest": float(row.get("oldbalanceDest", 0)),
        "newbalanceDest": float(row.get("newbalanceDest", 0)),
        "step": int(row.get("step", 0)),
        "type": str(row.get("type", "UNKNOWN")),
        "isFlaggedFraud": int(row.get("isFlaggedFraud", 0)),
    }


def _print_result(
    idx: int,
    true_label: int,
    payload: Dict[str, Any],
    result: Dict[str, Any],
) -> None:
    """Print a formatted result summary for one transaction."""
    divider = "─" * 60
    print(f"\n{divider}")
    print(f"  Transaction #{idx + 1}")
    print(f"  True label       : {'FRAUD' if true_label == 1 else 'LEGIT'}")
    print(f"  Amount           : {payload['amount']:,.2f}")
    print(f"  Type             : {payload['type']}")
    print(divider)
    print(f"  model_prediction : {result['model_prediction']}")
    print(f"  fraud_probability: {result['fraud_probability']:.4f}")
    print(f"  rule_risk_score  : {result['rule_risk_score']:.4f}")
    print(f"  risk_level       : {result['risk_level']}")
    print(f"  decision         : {result['decision']}")
    print(f"  threshold_used   : {result['threshold_used']}")
    print("  reasons:")
    for r in result.get("reasons", []):
        print(f"    • {r}")
    print("  decision_basis:")
    for b in result.get("decision_basis", []):
        print(f"    → {b}")
    print(divider)


def run_smoke_test() -> List[Dict[str, Any]]:
    """Run the smoke test and return the list of result records."""
    print("=" * 60)
    print("  AI Fraud Detection — Runtime Smoke Test")
    print("=" * 60)

    samples = _load_samples()
    if samples is None:
        print(
            f"\n⚠  Raw dataset not found at: {RAW_DATA_PATH}\n"
            "   Smoke test requires data/raw/transactions.csv.\n"
            "   Skipping test gracefully."
        )
        return []

    print(f"\nLoaded {len(samples)} sample transactions.")
    fraud_count = int((samples[TARGET_COLUMN] == 1).sum())
    legit_count = int((samples[TARGET_COLUMN] == 0).sum())
    print(f"  Fraud rows : {fraud_count}")
    print(f"  Legit rows : {legit_count}")

    # Clear any stale artifact cache before running
    _clear_artifact_cache()

    records: List[Dict[str, Any]] = []

    for idx, (_, row) in enumerate(samples.iterrows()):
        true_label = int(row.get(TARGET_COLUMN, -1))
        payload = _row_to_payload(row)

        try:
            result = predict_transaction(payload)
        except Exception as exc:
            print(f"\n  ⚠  Prediction failed for row {idx + 1}: {exc}")
            records.append({
                "index": idx,
                "true_label": true_label,
                "payload": payload,
                "error": str(exc),
            })
            continue

        _print_result(idx, true_label, payload, result)

        records.append({
            "index": idx,
            "true_label": true_label,
            "true_label_str": "fraud" if true_label == 1 else "legitimate",
            "payload": payload,
            "model_prediction": result["model_prediction"],
            "fraud_probability": result["fraud_probability"],
            "rule_risk_score": result["rule_risk_score"],
            "risk_level": result["risk_level"],
            "decision": result["decision"],
            "threshold_used": result["threshold_used"],
            "reasons": result["reasons"],
            "decision_basis": result["decision_basis"],
        })

    return records


def save_report(records: List[Dict[str, Any]]) -> None:
    """Persist the smoke test results as JSON."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_tested": len(records),
        "results": records,
    }
    with open(SMOKE_REPORT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(f"\n✓ Smoke test report saved to: {SMOKE_REPORT_PATH}")


def main() -> None:
    """CLI entry point."""
    records = run_smoke_test()
    if records:
        save_report(records)

        # Simple accuracy summary
        correct = sum(
            1
            for r in records
            if "model_prediction" in r
            and r["model_prediction"] == r.get("true_label_str")
        )
        total = len([r for r in records if "model_prediction" in r])
        if total > 0:
            print(f"\n  ML prediction accuracy on sample: {correct}/{total} ({correct/total:.0%})")
        print("\n  Smoke test complete.")
    else:
        print("\n  Smoke test skipped (no data available).")


if __name__ == "__main__":
    main()
