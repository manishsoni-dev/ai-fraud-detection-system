#!/usr/bin/env bash
# =============================================================================
# check_repo_clean.sh — Verify repo hygiene before committing / pushing
#
# Exits non-zero if any tracked files violate hygiene rules.
# Run from the repo root.
# =============================================================================
set -euo pipefail

FAIL=0

green() { printf '\033[0;32m%s\033[0m\n' "$*"; }
red()   { printf '\033[0;31m%s\033[0m\n' "$*"; }

echo "======================================================================"
echo "  AI Fraud Detection — Repo Hygiene Check"
echo "======================================================================"
echo ""

# ── Check 1: No uncommitted changes blocking a clean commit ──────────────────
echo "→ git status"
DIRTY=$(git status --short)
if [ -n "$DIRTY" ]; then
  echo "$DIRTY"
  echo ""
  # Not a hard failure — uncommitted working-tree changes are normal during dev
  printf '\033[2m  (Uncommitted changes present — not a failure, just informational)\033[0m\n'
else
  green "  ✓ Working tree is clean"
fi
echo ""

# ── Check 2: No junk files tracked in git ────────────────────────────────────
echo "→ Checking for tracked junk (venv, node_modules, data/raw, model artifacts, caches, dist, .env)"
JUNK=$(git ls-files | grep -E \
  'venv/|node_modules/|data/raw/|models/.*\.(joblib|pkl|pickle)|__pycache__/|\.pytest_cache/|\.DS_Store|__MACOSX/|/dist/|\.env$' \
  | grep -v '\.env\.example' \
  | grep -v 'frontend/\.env\.example' \
  || true)

if [ -n "$JUNK" ]; then
  red "  ✗ Tracked junk files found:"
  echo "$JUNK" | while IFS= read -r f; do
    red "    $f"
  done
  echo ""
  echo "  Fix with:  git rm --cached <file>"
  FAIL=$((FAIL + 1))
else
  green "  ✓ No tracked junk found"
fi
echo ""

# ── Check 3: reports/ only has .gitkeep ──────────────────────────────────────
echo "→ Checking reports/ — should only track .gitkeep"
TRACKED_REPORTS=$(git ls-files reports/ | grep -v '\.gitkeep' || true)
if [ -n "$TRACKED_REPORTS" ]; then
  red "  ✗ Generated reports are tracked (should be gitignored):"
  echo "$TRACKED_REPORTS" | while IFS= read -r f; do
    red "    $f"
  done
  echo "  Fix with:  git rm --cached $TRACKED_REPORTS"
  FAIL=$((FAIL + 1))
else
  green "  ✓ reports/ only tracks .gitkeep"
fi
echo ""

# ── Check 4: .env files not committed ────────────────────────────────────────
echo "→ Checking .env files not committed"
TRACKED_ENV=$(git ls-files | grep -E '(^|/)\.env$' || true)
if [ -n "$TRACKED_ENV" ]; then
  red "  ✗ .env file(s) are tracked:"
  echo "$TRACKED_ENV"
  FAIL=$((FAIL + 1))
else
  green "  ✓ No .env files committed"
fi
echo ""

# ── Summary ───────────────────────────────────────────────────────────────────
echo "======================================================================"
if [ "$FAIL" -eq 0 ]; then
  green "  ✅  Repo hygiene check passed."
else
  red   "  ❌  $FAIL hygiene issue(s) found. Fix before pushing."
  exit 1
fi
echo "======================================================================"
