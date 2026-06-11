#!/usr/bin/env bash
# =============================================================================
# start_backend_prod.sh — Production startup script for the FastAPI backend.
#
# Model and report bootstrap run inside the FastAPI startup lifecycle.
# =============================================================================
set -euo pipefail

# Ensure we are in the repository root directory
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PORT="${PORT:-8000}"

echo "======================================================================"
echo "  AI Fraud Detection - Production Backend Startup"
echo "======================================================================"
echo "  MODEL_PATH=${MODEL_PATH:-models/fraud_model.joblib}"
if [ -n "${MODEL_ARTIFACT_URL:-}" ]; then
    echo "  MODEL_ARTIFACT_URL=set"
else
    echo "  MODEL_ARTIFACT_URL=unset"
fi
echo "  STRICT_MODEL_REQUIRED=${STRICT_MODEL_REQUIRED:-false}"
echo "  GENERATE_REPORTS_ON_STARTUP=${GENERATE_REPORTS_ON_STARTUP:-false}"
echo "  PORT=${PORT}"
echo "======================================================================"
echo ""

echo "Starting FastAPI backend in production mode on port ${PORT}..."
# Using exec to replace the shell process with uvicorn (proper signal forwarding)
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
