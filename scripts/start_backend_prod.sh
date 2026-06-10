#!/usr/bin/env bash
# =============================================================================
# start_backend_prod.sh — Production startup script for the FastAPI backend.
#
# Optionally generates missing analytical reports before launching uvicorn.
# Controlled by the GENERATE_REPORTS_ON_STARTUP env var.
# =============================================================================
set -euo pipefail

# Ensure we are in the repository root directory
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PORT="${PORT:-8000}"

# Optionally run report bootstrap using the CLI module
if [ "${GENERATE_REPORTS_ON_STARTUP:-false}" = "true" ]; then
    echo "GENERATE_REPORTS_ON_STARTUP=true: Attempting report bootstrap..."
    # Run bootstrap but handle failure gracefully so the API can still start in degraded mode.
    python -m src.report_bootstrap || echo "Warning: Report bootstrap completed with warnings or error. Continuing to start FastAPI server."
else
    echo "GENERATE_REPORTS_ON_STARTUP=false: Skipping report bootstrap pre-run."
fi

echo "Starting FastAPI backend in production mode on port ${PORT}..."
# Using exec to replace the shell process with uvicorn (proper signal forwarding)
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
