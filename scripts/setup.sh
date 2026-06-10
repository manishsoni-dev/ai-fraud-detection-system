#!/usr/bin/env bash
# =============================================================================
# setup.sh — One-time project environment bootstrap
#
# Creates a Python venv, installs dependencies, and copies .env.example files.
# Usage:
#   ./scripts/setup.sh
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "======================================================================"
echo "  AI Fraud Detection — Environment Setup"
echo "======================================================================"

# 1. Python virtualenv
if [ ! -d .venv ]; then
  echo ""
  echo "Creating Python virtual environment (.venv)..."
  python3 -m venv .venv
  echo "  ✓ .venv created"
else
  echo "  ✓ .venv already exists"
fi

# Activate it for this script
# shellcheck disable=SC1091
source .venv/bin/activate

# 2. Upgrade pip and install Python deps
echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
echo "  ✓ Python dependencies installed"

# 3. Create .env from .env.example if missing
if [ ! -f .env ] && [ -f .env.example ]; then
  cp .env.example .env
  echo "  ✓ Created .env from .env.example"
fi

# 4. Frontend
if [ -d frontend ]; then
  echo ""
  echo "Installing Node.js frontend dependencies..."
  cd frontend
  npm install --silent
  if [ ! -f .env ] && [ -f .env.example ]; then
    cp .env.example .env
    echo "  ✓ Created frontend/.env from .env.example"
  fi
  cd "$ROOT"
  echo "  ✓ Frontend dependencies installed"
fi

# 5. Create necessary runtime directories
mkdir -p data/raw models reports

echo ""
echo "======================================================================"
echo "  Setup complete!"
echo ""
echo "  Activate your venv:  source .venv/bin/activate"
echo "  Train the model:     ./scripts/train.sh"
echo "  Run the demo:        ./scripts/demo.sh"
echo "======================================================================"
