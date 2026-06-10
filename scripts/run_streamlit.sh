#!/usr/bin/env bash
# =============================================================================
# run_streamlit.sh — Launch the legacy Streamlit dashboard
#
# Usage:
#   ./scripts/run_streamlit.sh
#   PORT=8501 ./scripts/run_streamlit.sh
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PORT="${PORT:-8501}"

echo "Starting Streamlit dashboard on http://localhost:${PORT} ..."
python -m streamlit run dashboard/streamlit_app.py --server.port "${PORT}"
