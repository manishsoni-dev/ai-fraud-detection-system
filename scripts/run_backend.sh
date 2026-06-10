#!/usr/bin/env bash
# =============================================================================
# run_backend.sh — Start the FastAPI REST API server
#
# Usage:
#   ./scripts/run_backend.sh
#   PORT=9000 ./scripts/run_backend.sh
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PORT="${PORT:-8000}"

echo "Starting FastAPI backend on http://127.0.0.1:${PORT} ..."
echo "  Swagger UI  → http://127.0.0.1:${PORT}/docs"
echo "  ReDoc       → http://127.0.0.1:${PORT}/redoc"
echo ""

python -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT}" --reload
