#!/usr/bin/env bash
# =============================================================================
# demo.sh — Full end-to-end local demo runner
#
# Usage:
#   ./scripts/demo.sh             # run everything (requires trained model)
#   ./scripts/demo.sh --no-ui     # skip frontend, API only
#   ./scripts/demo.sh --help
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

NO_UI=false
for arg in "$@"; do
  case $arg in
    --no-ui)   NO_UI=true ;;
    --help|-h)
      echo "Usage: $0 [--no-ui] [--help]"
      echo "  --no-ui   Start API server only (skip React frontend)"
      exit 0 ;;
  esac
done

echo "======================================================================"
echo "  AI Fraud Detection System — Local Demo"
echo "======================================================================"

# 1. Check Python environment
if ! command -v python &>/dev/null; then
  echo "ERROR: python not found. Activate your virtualenv first."
  exit 1
fi

# 2. Check model artifact exists
if [ ! -f models/fraud_model.joblib ]; then
  echo ""
  echo "WARNING: models/fraud_model.joblib not found."
  echo "The API will start with model_loaded=false."
  echo "To train: python main.py"
  echo ""
fi

# 3. Generate analytical reports if model exists
if [ -f models/fraud_model.joblib ]; then
  echo ""
  echo "Generating analytical reports..."
  python -m src.policy_evaluate   && echo "  ✓ policy_evaluate"
  python -m src.rule_diagnostics  && echo "  ✓ rule_diagnostics"
  python -m src.policy_calibrate  && echo "  ✓ policy_calibrate"
  python -m src.error_analysis    && echo "  ✓ error_analysis"
fi

# 4. Start the FastAPI backend (background)
echo ""
echo "Starting FastAPI backend on http://127.0.0.1:8000 ..."
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!
echo "  PID: $BACKEND_PID"

# Wait until the backend is ready (up to 10s)
for i in {1..10}; do
  if curl -sf http://127.0.0.1:8000/health > /dev/null 2>&1; then
    echo "  ✓ Backend is up"
    break
  fi
  sleep 1
done

# 5. Start React frontend (optional)
if [ "$NO_UI" = false ]; then
  if [ -d frontend ]; then
    echo ""
    echo "Starting React frontend..."
    cd frontend
    npm run dev &
    FRONTEND_PID=$!
    cd "$ROOT"
    echo "  PID: $FRONTEND_PID"
    echo "  Open http://localhost:5173"
  else
    echo "WARNING: frontend/ directory not found, skipping UI."
  fi
fi

echo ""
echo "======================================================================"
echo "  Demo running. Press Ctrl+C to stop all services."
echo "  API docs: http://127.0.0.1:8000/docs"
echo "======================================================================"

# Trap Ctrl+C to cleanly kill background processes
cleanup() {
  echo ""
  echo "Stopping services..."
  kill "$BACKEND_PID" 2>/dev/null || true
  [ -n "${FRONTEND_PID:-}" ] && kill "$FRONTEND_PID" 2>/dev/null || true
  exit 0
}
trap cleanup SIGINT SIGTERM

wait
