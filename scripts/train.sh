#!/usr/bin/env bash
# =============================================================================
# train.sh — Reproducible model training script
#
# Usage:
#   ./scripts/train.sh
#   ./scripts/train.sh --inspect-only   # run data inspection, skip training
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

INSPECT_ONLY=false
for arg in "$@"; do
  case $arg in
    --inspect-only) INSPECT_ONLY=true ;;
    --help|-h)
      echo "Usage: $0 [--inspect-only]"
      exit 0 ;;
  esac
done

echo "======================================================================"
echo "  AI Fraud Detection — Model Training"
echo "======================================================================"

if [ ! -f data/raw/transactions.csv ]; then
  echo "ERROR: data/raw/transactions.csv not found."
  echo "Download the PaySim dataset from Kaggle and place it there."
  exit 1
fi

echo ""
echo "Step 1: Inspect dataset..."
python -m src.inspect_data
echo "  ✓ Inspection complete"

if [ "$INSPECT_ONLY" = true ]; then
  echo "  (--inspect-only mode, skipping training)"
  exit 0
fi

echo ""
echo "Step 2: Profile dataset (fraud-aware sampling preview)..."
python -m src.data_profile
echo "  ✓ Profile complete"

echo ""
echo "Step 3: Train model..."
python main.py
echo "  ✓ Training complete"

echo ""
echo "Step 4: Generate analytical reports..."
python -m src.policy_evaluate  && echo "  ✓ policy_evaluate"
python -m src.rule_diagnostics && echo "  ✓ rule_diagnostics"
python -m src.policy_calibrate && echo "  ✓ policy_calibrate"
python -m src.error_analysis   && echo "  ✓ error_analysis"

echo ""
echo "======================================================================"
echo "  Training pipeline complete. Artifacts saved to models/ and reports/"
echo "======================================================================"
