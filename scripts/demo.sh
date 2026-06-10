#!/usr/bin/env bash
# =============================================================================
# demo.sh — Full end-to-end local demo runner
#
# Usage:
#   ./scripts/demo.sh             # start API + React frontend
#   ./scripts/demo.sh --no-ui     # API server only
#   PORT=9000 ./scripts/demo.sh   # custom port
#   ./scripts/demo.sh --help
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PORT="${PORT:-8000}"
NO_UI=false
FRONTEND_PID=""

for arg in "$@"; do
  case $arg in
    --no-ui)   NO_UI=true ;;
    --help|-h)
      echo "Usage: $0 [--no-ui] [--help]"
      echo "  --no-ui         Start API server only, skip React frontend"
      echo "  PORT=<n>        Override API port (default: 8000)"
      exit 0 ;;
  esac
done

echo "======================================================================"
echo "  AI Fraud Detection System — Local Demo"
echo "======================================================================"

# ── Pre-flight checks ────────────────────────────────────────────────────────
if ! command -v python &>/dev/null; then
  echo "ERROR: python not found. Activate your virtualenv first."
  exit 1
fi

if [ ! -f models/fraud_model.joblib ]; then
  echo ""
  echo "  ⚠  WARNING: models/fraud_model.joblib not found."
  echo "     The API will start with model_loaded=false."
  echo "     To train: ./scripts/train.sh"
  echo ""
fi

# ── Generate reports if model is available ───────────────────────────────────
if [ -f models/fraud_model.joblib ]; then
  echo ""
  echo "Generating analytical reports..."
  python -m src.policy_evaluate  && echo "  ✓ policy_evaluate"
  python -m src.rule_diagnostics && echo "  ✓ rule_diagnostics"
  python -m src.policy_calibrate && echo "  ✓ policy_calibrate"
  python -m src.error_analysis   && echo "  ✓ error_analysis"
fi

# ── Start FastAPI backend ────────────────────────────────────────────────────
echo ""
echo "Starting FastAPI backend..."
python -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT}" &
BACKEND_PID=$!

# Wait until backend is ready (up to 15s)
echo -n "  Waiting for API"
for i in {1..15}; do
  if curl -sf "http://127.0.0.1:${PORT}/health" > /dev/null 2>&1; then
    echo " ✓"
    break
  fi
  echo -n "."
  sleep 1
done

# ── Start React frontend ─────────────────────────────────────────────────────
if [ "$NO_UI" = false ]; then
  if [ -d frontend ]; then
    echo ""
    echo "Starting React frontend..."
    export VITE_API_BASE_URL="http://127.0.0.1:${PORT}"
    cd frontend && npm run dev &
    FRONTEND_PID=$!
    cd "$ROOT"
    sleep 2
  else
    echo "  ⚠  frontend/ not found — skipping UI."
  fi
fi

# ── Print access URLs ────────────────────────────────────────────────────────
echo ""
echo "======================================================================"
echo "  ✅  Demo is running — press Ctrl+C to stop all services"
echo ""
echo "  React Dashboard  →  http://localhost:5173"
echo "  API Swagger UI   →  http://127.0.0.1:${PORT}/docs"
echo "  API Health       →  http://127.0.0.1:${PORT}/health"
echo "======================================================================"
echo ""

# ── Graceful shutdown ────────────────────────────────────────────────────────
cleanup() {
  echo ""
  echo "Stopping all services..."
  kill "$BACKEND_PID" 2>/dev/null || true
  [ -n "$FRONTEND_PID" ] && kill "$FRONTEND_PID" 2>/dev/null || true
  echo "  ✓ Done"
  exit 0
}
trap cleanup SIGINT SIGTERM

wait
