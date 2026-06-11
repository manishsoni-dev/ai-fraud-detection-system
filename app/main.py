"""FastAPI application for the AI Fraud Detection Risk Engine.

Endpoints
---------
GET  /health             — Liveness check; reports model and artifact status.
GET  /model-info         — Returns metadata from the trained model artifact.
GET  /threshold-info     — Reports the active decision threshold and its source.
GET  /artifact-status    — Reports model artifact availability and source.
GET  /report-status      — Reports whether all analytical report files are present.
POST /predict            — Scores a single transaction for fraud risk.
GET  /policy-metrics     — Aggregate policy performance over the held-out test set.
GET  /policy-recommendation — Calibrated optimal thresholds.
GET  /rule-diagnostics   — False-review root-cause analysis.
GET  /error-analysis     — Missed frauds and false block breakdown.

Run locally
-----------
    uvicorn app.main:app --reload

Interactive docs
----------------
    http://127.0.0.1:8000/docs   (Swagger UI)
    http://127.0.0.1:8000/redoc  (ReDoc)
"""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from src.artifacts import ensure_model_artifact
from src.config import (
    CORS_ALLOW_ORIGINS,
    DEFAULT_PREDICTION_THRESHOLD,
    GENERATE_REPORTS_ON_STARTUP,
    REPORTS_DIR,
    STRICT_MODEL_REQUIRED,
    THRESHOLD_SUMMARY_PATH,
)
from src.predict import (
    get_model_info,
    load_model_artifact,
    load_recommended_threshold,
    predict_transaction,
)
from src.report_bootstrap import ensure_reports_if_enabled, report_files_status

from .schemas import PredictionResponse, ThresholdInfoResponse, TransactionInput

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Startup lifecycle
# ---------------------------------------------------------------------------

_ARTIFACT_STATUS: Dict[str, Any] = {
    "available": False,
    "path": "",
    "source": "missing",
    "message": "Startup not yet completed.",
}

_REPORT_STATUS: Dict[str, Any] = {
    "bootstrap_enabled": False,
    "generate_reports_on_startup": GENERATE_REPORTS_ON_STARTUP,
    "reports_available": False,
    "required_files": [],
    "existing_files": [],
    "missing_files": [],
    "files": [],
    "message": "Startup not yet completed.",
}


def _report_status_payload(status_info: Dict[str, Any]) -> Dict[str, Any]:
    """Return the stable /report-status response shape with fresh file status."""
    file_status = report_files_status()
    reports_are_available = len(file_status["missing_files"]) == 0
    generate_on_startup = status_info.get(
        "generate_reports_on_startup",
        GENERATE_REPORTS_ON_STARTUP,
    )
    message = status_info.get("message")
    if not message or message == "Startup not yet completed.":
        message = (
            "All required analytical reports are available."
            if reports_are_available
            else "Some analytical reports are missing."
        )

    return {
        **status_info,
        **file_status,
        "reports_available": reports_are_available,
        "generate_reports_on_startup": generate_on_startup,
        "bootstrap_enabled": status_info.get("bootstrap_enabled", generate_on_startup),
        "message": message,
    }


@asynccontextmanager
async def lifespan(application: FastAPI):  # noqa: ARG001
    """Run model artifact check and optional report bootstrap on startup; log result."""
    global _ARTIFACT_STATUS, _REPORT_STATUS  # noqa: PLW0603

    status_info = ensure_model_artifact()
    _ARTIFACT_STATUS = status_info

    if status_info["available"]:
        log.info("✓ Model artifact ready: %s (source=%s)", status_info["path"], status_info["source"])
    else:
        log.warning("⚠  Model artifact unavailable: %s", status_info["message"])
        if STRICT_MODEL_REQUIRED:
            raise RuntimeError(
                "STRICT_MODEL_REQUIRED=true but model artifact is missing. "
                "Set MODEL_ARTIFACT_URL or place the artifact at the configured MODEL_PATH."
            )

    # Conditionally regenerate analytical reports (controlled by
    # GENERATE_REPORTS_ON_STARTUP env var; default=false for local dev).
    report_status = ensure_reports_if_enabled()
    _REPORT_STATUS = _report_status_payload(report_status)
    if report_status.get("reports_available"):
        log.info("✓ Analytical reports available.")
    else:
        log.warning(
            "⚠  Some analytical reports are missing — report endpoints will return 404. "
            "Set GENERATE_REPORTS_ON_STARTUP=true or run './scripts/run_reports.sh'."
        )

    yield  # application is running

    log.info("AI Fraud Detection API shutting down.")


# ---------------------------------------------------------------------------
# Application instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AI Fraud Detection Risk Engine",
    description=(
        "REST API for real-time transaction fraud scoring. "
        "Returns ML fraud probability, rule-based risk score, risk level, "
        "and a final business decision (allow / review / block)."
    ),
    version="2.0.0",
    contact={"name": "AI Fraud Detection System"},
    license_info={"name": "MIT"},
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS — configured via CORS_ALLOW_ORIGINS env var
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOW_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get(
    "/health",
    summary="Health check",
    response_description="Service status, model availability, and artifact info.",
    tags=["Operations"],
)
def health() -> Dict[str, Any]:
    """Return the service status and whether the model artifact is loaded.

    This endpoint is safe to call repeatedly (e.g. from a load-balancer
    health probe) because it does **not** raise an error when the model is
    absent — it reports ``model_loaded: false`` instead.
    """
    model_loaded = False
    try:
        load_model_artifact()
        model_loaded = True
    except Exception:
        model_loaded = False

    return {
        "status": "ok",
        "service": "AI Fraud Detection Risk Engine",
        "model_loaded": model_loaded,
        "artifact_available": _ARTIFACT_STATUS.get("available", False),
        "artifact_source": _ARTIFACT_STATUS.get("source", "unknown"),
    }


@app.get(
    "/artifact-status",
    summary="Model artifact availability",
    response_description="Reports whether the model artifact is present and where it came from.",
    tags=["Operations"],
)
def artifact_status() -> Dict[str, Any]:
    """Return the model artifact availability status captured at startup.

    Useful for deployment smoke tests and monitoring dashboards.
    Source is one of: ``"local"`` | ``"downloaded"`` | ``"missing"``.
    """
    return _ARTIFACT_STATUS


@app.get(
    "/report-status",
    summary="Analytical report file availability",
    response_description="Reports whether the four analytical JSON reports are present on disk.",
    tags=["Operations"],
)
def report_status() -> Dict[str, Any]:
    """Return the analytical report availability status captured at startup.

    The four reports served by the API report-endpoints are:
    ``policy_evaluation.json``, ``policy_recommendation.json``,
    ``rule_diagnostics.json``, and ``error_analysis.json``.

    When ``reports_available`` is ``false`` the report endpoints return 404.
    Run ``./scripts/run_reports.sh`` or set ``GENERATE_REPORTS_ON_STARTUP=true``
    to populate the reports before starting the server.
    """
    return _report_status_payload(_REPORT_STATUS)


@app.get(
    "/model-info",
    summary="Model metadata",
    response_description="Metadata extracted from the trained model artifact.",
    tags=["Operations"],
)
def model_info() -> Dict[str, Any]:
    """Return metadata stored in the trained model artifact.

    Raises
    ------
    503 Service Unavailable
        If the model artifact has not been trained / is not available on disk.
    """
    try:
        info = get_model_info()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load model info: {exc}",
        ) from exc

    return info


@app.get(
    "/threshold-info",
    response_model=ThresholdInfoResponse,
    summary="Active decision threshold",
    response_description="Reports which threshold will be used by /predict and where it came from.",
    tags=["Operations"],
)
def threshold_info() -> ThresholdInfoResponse:
    """Return the decision threshold that /predict uses and its source.

    The threshold is loaded from ``reports/threshold_summary.json`` when that
    file exists; otherwise the hard-coded default from ``src.config`` is used.
    This endpoint lets callers inspect the active threshold without making a
    dummy prediction.
    """
    thr, source = load_recommended_threshold(default=DEFAULT_PREDICTION_THRESHOLD)
    summary_available = Path(THRESHOLD_SUMMARY_PATH).exists()
    return ThresholdInfoResponse(
        threshold_used_by_prediction=thr,
        threshold_source=source,
        default_threshold=DEFAULT_PREDICTION_THRESHOLD,
        threshold_summary_available=summary_available,
    )


@app.post(
    "/predict",
    response_model=PredictionResponse,
    summary="Score a transaction for fraud",
    response_description="Fraud prediction result with ML probability, rule risk, and final decision.",
    tags=["Prediction"],
    status_code=status.HTTP_200_OK,
)
def predict(transaction: TransactionInput) -> PredictionResponse:
    """Score a single financial transaction for fraud risk.

    The response separates **ML model prediction** from **business decision**:

    - ``model_prediction`` reflects only the ML model probability vs. threshold.
    - ``rule_risk_score`` is computed independently by deterministic rules.
    - ``decision`` (allow / review / block) is derived from both signals so
      that rule-flagged transactions are never silently approved by a low
      model probability alone.

    Parameters
    ----------
    transaction : TransactionInput
        The transaction fields to score.

    Returns
    -------
    PredictionResponse
        ML prediction, probabilities, rule risk, risk level, final decision,
        and human-readable explanations.

    Raises
    ------
    503 Service Unavailable
        If the trained model artifact is not available on disk.
    422 Unprocessable Entity
        If required transaction fields are missing or invalid.
    500 Internal Server Error
        If prediction fails for an unexpected reason.
    """
    # Surface a clear message when the model is absent
    if not _ARTIFACT_STATUS.get("available", False):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Model artifact is missing. "
                "Set MODEL_ARTIFACT_URL or place the model at models/fraud_model.joblib."
            ),
        )

    payload = transaction.model_dump()

    try:
        result = predict_transaction(payload)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {exc}",
        ) from exc

    return PredictionResponse(**result)


# ---------------------------------------------------------------------------
# Report endpoints (read pre-generated JSON from reports/)
# ---------------------------------------------------------------------------


def _load_report(filename: str, not_found_hint: str) -> Dict[str, Any]:
    """Load a JSON report file from REPORTS_DIR; raise appropriate HTTP errors."""
    report_path = REPORTS_DIR / filename
    if not report_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=not_found_hint,
        )
    try:
        with open(report_path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load {filename}: {exc}",
        ) from exc


@app.get(
    "/policy-metrics",
    summary="Decision Policy Metrics",
    response_description="Summary metrics from the decision policy evaluation over the test set.",
    tags=["Operations"],
)
def policy_metrics() -> Dict[str, Any]:
    """Return the summary metrics from policy evaluation over the test set."""
    return _load_report(
        "policy_evaluation.json",
        "Policy evaluation report not found. Run 'python -m src.policy_evaluate' first.",
    )


@app.get(
    "/policy-recommendation",
    summary="Decision Policy Recommendation",
    response_description="Recommended risk thresholds based on calibration.",
    tags=["Operations"],
)
def policy_recommendation() -> Dict[str, Any]:
    """Return the recommended risk thresholds from policy calibration."""
    return _load_report(
        "policy_recommendation.json",
        "Policy recommendation not found. Run 'python -m src.policy_calibrate' first.",
    )


@app.get(
    "/rule-diagnostics",
    summary="Rule Diagnostics Report",
    response_description="Diagnostics evaluating false reviews and rule flag drivers.",
    tags=["Operations"],
)
def rule_diagnostics() -> Dict[str, Any]:
    """Return the rule diagnostics report."""
    return _load_report(
        "rule_diagnostics.json",
        "Run 'python -m src.rule_diagnostics' after 'python -m src.policy_evaluate'.",
    )


@app.get(
    "/error-analysis",
    summary="Error Analysis Report",
    response_description="Analysis of missed frauds, false blocks, and false reviews.",
    tags=["Operations"],
)
def error_analysis() -> Dict[str, Any]:
    """Return the error analysis report."""
    return _load_report(
        "error_analysis.json",
        "Run 'python -m src.error_analysis' after 'python -m src.policy_evaluate'.",
    )
