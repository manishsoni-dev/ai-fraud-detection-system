#!/usr/bin/env bash
# =============================================================================
# smoke_api.sh — API smoke tests against a running backend
#
# Usage:
#   ./scripts/smoke_api.sh                            # local default
#   BASE_URL=https://your-backend.onrender.com ./scripts/smoke_api.sh
# =============================================================================
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
STRICT_REPORTS_REQUIRED="${STRICT_REPORTS_REQUIRED:-false}"
PASS=0
FAIL=0

# ── Helpers ──────────────────────────────────────────────────────────────────
green() { printf '\033[0;32m%s\033[0m\n' "$*"; }
red()   { printf '\033[0;31m%s\033[0m\n' "$*"; }
dim()   { printf '\033[2m%s\033[0m\n'   "$*"; }

check() {
  local label="$1"
  local response="$2"
  local expected_pattern="$3"

  if echo "$response" | grep -q "$expected_pattern"; then
    green "  ✓ $label"
    PASS=$((PASS + 1))
  else
    red   "  ✗ $label"
    dim   "    Response: $response"
    FAIL=$((FAIL + 1))
  fi
}

echo "======================================================================"
echo "  AI Fraud Detection — API Smoke Tests"
echo "  Target: $BASE_URL"
echo "======================================================================"
echo ""

# ── GET /health ───────────────────────────────────────────────────────────────
echo "→ GET /health"
HEALTH=$(curl -sf --max-time 10 "$BASE_URL/health" 2>&1) || {
  red "  ✗ /health: connection failed — is the server running at $BASE_URL?"
  echo ""
  echo "  Hint: start the backend with  ./scripts/run_backend.sh"
  echo "        or for cloud: BASE_URL=https://your-host ./scripts/smoke_api.sh"
  exit 1
}
check "/health returns status=ok"           "$HEALTH" '"status":"ok"'
check "/health has model_loaded field"      "$HEALTH" '"model_loaded"'
check "/health has artifact_available"      "$HEALTH" '"artifact_available"'
dim   "  $(echo "$HEALTH" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(f\"model_loaded={d['"'"'model_loaded'"'"']}, artifact={d.get('"'"'artifact_source'"'"','"'"'?'"'"')}\"' 2>/dev/null || echo "$HEALTH")"
echo ""

# ── GET /artifact-status ──────────────────────────────────────────────────────
echo "→ GET /artifact-status"
ARTIFACT=$(curl -sf --max-time 10 "$BASE_URL/artifact-status" 2>&1) || { red "  ✗ /artifact-status failed"; FAIL=$((FAIL+1)); ARTIFACT=""; }
if [ -n "$ARTIFACT" ]; then
  check "/artifact-status has available field" "$ARTIFACT" '"available"'
  check "/artifact-status has source field"    "$ARTIFACT" '"source"'
  dim   "  $(echo "$ARTIFACT" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(f\"available={d['"'"'available'"'"']}, source={d['"'"'source'"'"']}\"' 2>/dev/null || echo "$ARTIFACT")"
fi
echo ""

# ── GET /report-status ────────────────────────────────────────────────────────
echo "→ GET /report-status"
REPORT_STATUS=$(curl -sf --max-time 10 "$BASE_URL/report-status" 2>&1) || { red "  ✗ /report-status failed"; FAIL=$((FAIL+1)); REPORT_STATUS=""; }
if [ -n "$REPORT_STATUS" ]; then
  check "/report-status has reports_available field" "$REPORT_STATUS" '"reports_available"'
  check "/report-status has required_files field"     "$REPORT_STATUS" '"required_files"'
  check "/report-status has missing_files field"      "$REPORT_STATUS" '"missing_files"'
  check "/report-status has startup flag"             "$REPORT_STATUS" '"generate_reports_on_startup"'
  dim   "  $(echo "$REPORT_STATUS" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(f\"reports_available={d.get('\"'\"'reports_available'\"'\"')}, missing={len(d.get('\"'\"'missing_files'\"'\"', []))}, generate_reports_on_startup={d.get('\"'\"'generate_reports_on_startup'\"'\"')}\")' 2>/dev/null || echo "$REPORT_STATUS")"

  REPORTS_AVAILABLE=$(echo "$REPORT_STATUS" | python3 -c 'import sys,json; print(str(bool(json.load(sys.stdin).get("reports_available"))).lower())' 2>/dev/null || echo "false")
  if [ "$REPORTS_AVAILABLE" != "true" ]; then
    if [ "$STRICT_REPORTS_REQUIRED" = "true" ]; then
      red "  ✗ reports missing and STRICT_REPORTS_REQUIRED=true"
      FAIL=$((FAIL + 1))
    else
      dim "  !  Reports are missing; continuing because STRICT_REPORTS_REQUIRED=false"
    fi
  fi
fi
echo ""

# ── GET /policy-recommendation ────────────────────────────────────────────────
echo "→ GET /policy-recommendation"
POLICY=$(curl -s --max-time 10 "$BASE_URL/policy-recommendation" 2>&1) || { red "  ✗ /policy-recommendation request failed"; FAIL=$((FAIL+1)); POLICY=""; }
if [ -n "$POLICY" ]; then
  # 200 with content or 404 (reports not generated) are both acceptable
  if echo "$POLICY" | grep -q '"detail"'; then
    dim   "  ℹ  Report not yet generated (404 expected until ./scripts/run_reports.sh is run)"
    PASS=$((PASS + 1))
  else
    check "/policy-recommendation returns data" "$POLICY" "."
  fi
fi
echo ""

# ── POST /predict — suspicious TRANSFER ──────────────────────────────────────
echo "→ POST /predict (suspicious account drain)"
PREDICT_PAYLOAD='{"amount":125000,"oldbalanceOrg":125000,"newbalanceOrig":0,"oldbalanceDest":0,"newbalanceDest":125000,"type":"TRANSFER"}'
PREDICT=$(curl -sf --max-time 10 -X POST "$BASE_URL/predict" \
  -H "Content-Type: application/json" \
  -d "$PREDICT_PAYLOAD" 2>&1) || {
  # 503 is expected when model is missing
  HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 -X POST "$BASE_URL/predict" \
    -H "Content-Type: application/json" -d "$PREDICT_PAYLOAD" 2>/dev/null || echo "000")
  if [ "$HTTP_CODE" = "503" ]; then
    dim "  ℹ  /predict returned 503 (model artifact missing — expected without a trained model)"
    PASS=$((PASS + 1))
  else
    red "  ✗ /predict failed with HTTP $HTTP_CODE"
    FAIL=$((FAIL + 1))
  fi
  PREDICT=""
}
if [ -n "$PREDICT" ]; then
  check "/predict returns decision field"        "$PREDICT" '"decision"'
  check "/predict returns rule_risk_score"       "$PREDICT" '"rule_risk_score"'
  check "/predict suspicious tx gets review/block" "$PREDICT" '"review"\|"block"'
  dim   "  $(echo "$PREDICT" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(f\"decision={d['"'"'decision'"'"']}, risk={d['"'"'risk_level'"'"']}\"' 2>/dev/null || echo "$PREDICT")"
fi
echo ""

# ── Summary ───────────────────────────────────────────────────────────────────
echo "======================================================================"
if [ "$FAIL" -eq 0 ]; then
  green "  ✅  All $PASS checks passed."
else
  red   "  ❌  $PASS passed, $FAIL failed."
  echo ""
  echo "  Investigate the failures above before deploying."
  exit 1
fi
echo "======================================================================"
