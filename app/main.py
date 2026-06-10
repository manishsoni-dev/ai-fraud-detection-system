"""FastAPI application for the AI Fraud Detection Risk Engine.

Endpoints
---------
GET  /health          — Liveness check; reports model availability.
GET  /model-info      — Returns metadata from the trained model artifact.
GET  /threshold-info  — Reports the active decision threshold and its source.
POST /predict         — Scores a single transaction for fraud risk.

Run locally
-----------
    uvicorn app.main:app --reload

Interactive docs
----------------
    http://127.0.0.1:8000/docs   (Swagger UI)
    http://127.0.0.1:8000/redoc  (ReDoc)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, status

from src.predict import (
    get_model_info,
    load_model_artifact,
    load_recommended_threshold,
    predict_transaction,
)
from src.config import DEFAULT_PREDICTION_THRESHOLD, REPORTS_DIR, THRESHOLD_SUMMARY_PATH

from .schemas import PredictionResponse, ThresholdInfoResponse, TransactionInput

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
    contact={
        "name": "AI Fraud Detection System",
    },
    license_info={
        "name": "MIT",
    },
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get(
    "/health",
    summary="Health check",
    response_description="Service status and model availability.",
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
    }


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


@app.get(
    "/policy-metrics",
    summary="Decision Policy Metrics",
    response_description="Summary metrics from the decision policy evaluation over the test set.",
    tags=["Operations"],
)
def policy_metrics() -> Dict[str, Any]:
    """Return the summary metrics from policy evaluation over the test set.

    Raises
    ------
    404 Not Found
        If the policy evaluation report has not been generated yet.
    """
    report_path = REPORTS_DIR / "policy_evaluation.json"
    if not report_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy evaluation report not found. Run 'python -m src.policy_evaluate' first.",
        )
    try:
        import json
        with open(report_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load policy metrics: {exc}",
        ) from exc


@app.get(
    "/policy-recommendation",
    summary="Decision Policy Recommendation",
    response_description="Recommended risk thresholds based on calibration.",
    tags=["Operations"],
)
def policy_recommendation() -> Dict[str, Any]:
    """Return the recommended risk thresholds from policy calibration.

    Raises
    ------
    404 Not Found
        If the policy recommendation report has not been generated yet.
    """
    report_path = REPORTS_DIR / "policy_recommendation.json"
    if not report_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Policy recommendation report not found. Run 'python -m src.policy_calibrate' first.",
        )
    try:
        import json
        with open(report_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load policy recommendation: {exc}",
        ) from exc


@app.get(
    "/rule-diagnostics",
    summary="Rule Diagnostics Report",
    response_description="Diagnostics evaluating false reviews and rule flag drivers.",
    tags=["Operations"],
)
def rule_diagnostics() -> Dict[str, Any]:
    """Return the rule diagnostics report.

    Raises
    ------
    404 Not Found
        If the rule diagnostics report has not been generated yet.
    """
    report_path = REPORTS_DIR / "rule_diagnostics.json"
    if not report_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run python -m src.rule_diagnostics after python -m src.policy_evaluate.",
        )
    try:
        import json
        with open(report_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load rule diagnostics: {exc}",
        ) from exc


@app.get(
    "/error-analysis",
    summary="Error Analysis Report",
    response_description="Analysis of missed frauds, false blocks, and false reviews.",
    tags=["Operations"],
)
def error_analysis() -> Dict[str, Any]:
    """Return the error analysis report.

    Raises
    ------
    404 Not Found
        If the error analysis report has not been generated yet.
    """
    report_path = REPORTS_DIR / "error_analysis.json"
    if not report_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run python -m src.error_analysis after python -m src.policy_evaluate.",
        )
    try:
        import json
        with open(report_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load error analysis: {exc}",
        ) from exc

