#!/usr/bin/env bash
# =============================================================================
# run_frontend.sh — Start the React TypeScript frontend dev server
#
# Usage:
#   ./scripts/run_frontend.sh
#   VITE_API_BASE_URL=http://127.0.0.1:9000 ./scripts/run_frontend.sh
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/frontend"

export VITE_API_BASE_URL="${VITE_API_BASE_URL:-http://127.0.0.1:8000}"

echo "Starting React frontend dev server..."
echo "  Connecting to API: $VITE_API_BASE_URL"
echo "  Open http://localhost:5173"
echo ""

npm run dev
