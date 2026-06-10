#!/usr/bin/env bash
# =============================================================================
# run_reports.sh — Generate all analytical reports from a trained model
#
# Requires: models/fraud_model.joblib must exist (run train.sh first)
# Outputs:  reports/*.json, reports/*.csv
#
# Usage:
#   ./scripts/run_reports.sh
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "======================================================================"
echo "  AI Fraud Detection — Report Generation"
echo "======================================================================"

if [ ! -f models/fraud_model.joblib ]; then
  echo ""
  echo "ERROR: models/fraud_model.joblib not found."
  echo "Run './scripts/train.sh' first to train the model."
  exit 1
fi

echo ""
echo "Generating policy evaluation report..."
python -m src.policy_evaluate
echo "  ✓ reports/policy_evaluation.json"
echo "  ✓ reports/policy_evaluation.csv"

echo ""
echo "Generating rule diagnostics report..."
python -m src.rule_diagnostics
echo "  ✓ reports/rule_diagnostics.json"
echo "  ✓ reports/rule_diagnostics.csv"

echo ""
echo "Generating policy calibration report..."
python -m src.policy_calibrate
echo "  ✓ reports/policy_calibration.json"
echo "  ✓ reports/policy_calibration.csv"
echo "  ✓ reports/policy_recommendation.json"

echo ""
echo "Generating error analysis report..."
python -m src.error_analysis
echo "  ✓ reports/error_analysis.json"

echo ""
echo "======================================================================"
echo "  All reports generated successfully."
echo "  The React dashboard and API will now serve live data."
echo "======================================================================"
