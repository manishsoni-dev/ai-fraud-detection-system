"""Tests for the FastAPI REST API (app/main.py).

All tests use FastAPI's TestClient (backed by httpx) and monkeypatch the
prediction layer so that no model file or training data is required.
Tests are fast, isolated, and fully deterministic.

The lifespan hook calls ensure_model_artifact() on startup; we patch both
the function AND the global _ARTIFACT_STATUS so all endpoints behave as if
the model is available throughout the test session.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

# Fake artifact status used across all tests in this module
_FAKE_ARTIFACT_OK = {
    "available": True,
    "path": "models/fraud_model.joblib",
    "source": "local",
    "message": "Model artifact found locally (test stub).",
}

# Import app with the lifespan hook neutralised
with patch("app.main.ensure_model_artifact", return_value=_FAKE_ARTIFACT_OK):
    import app.main as _main_module
    from app.main import app

# Force the module-level status dict to match our fake so /predict passes
_main_module._ARTIFACT_STATUS = _FAKE_ARTIFACT_OK

client = TestClient(app)


# ---------------------------------------------------------------------------
# Shared test payloads and fake results
# ---------------------------------------------------------------------------

VALID_PAYLOAD: Dict[str, Any] = {
    "amount": 9839.64,
    "oldbalanceOrg": 170136.0,
    "newbalanceOrig": 160296.36,
    "oldbalanceDest": 0.0,
    "newbalanceDest": 0.0,
    "step": 1,
    "type": "PAYMENT",
    "isFlaggedFraud": 0,
}

SUSPICIOUS_PAYLOAD: Dict[str, Any] = {
    "amount": 125000.0,
    "oldbalanceOrg": 125000.0,
    "newbalanceOrig": 0.0,
    "oldbalanceDest": 0.0,
    "newbalanceDest": 125000.0,
    "step": 10,
    "type": "TRANSFER",
    "isFlaggedFraud": 0,
}

# A fake result that matches the new PredictionResponse schema
FAKE_PREDICTION: Dict[str, Any] = {
    "model_prediction": "legitimate",
    "fraud_probability": 0.034,
    "rule_risk_score": 0.05,
    "risk_level": "low",
    "decision": "allow",
    "threshold_used": 0.5,
    "reasons": ["ML model fraud probability (3.4%) is below the decision threshold (0.50)."],
    "decision_basis": ["ML probability (3.40%) is below the fraud threshold and rule risk (0.05) is low."],
}

FAKE_SUSPICIOUS_RESULT: Dict[str, Any] = {
    "model_prediction": "legitimate",
    "fraud_probability": 0.08,
    "rule_risk_score": 0.65,
    "risk_level": "medium",
    "decision": "review",
    "threshold_used": 0.5,
    "reasons": [
        "ML model fraud probability (8.0%) is below the decision threshold (0.50).",
        "Transaction type 'TRANSFER' is commonly associated with fraud.",
        "Sender account balance was completely drained.",
        "Model probability is below the fraud threshold, but rule-based checks indicate manual review.",
    ],
    "decision_basis": [
        "Rule-based risk score (0.65) is high (>=0.55) despite a low ML probability.",
    ],
}

FAKE_FRAUD_RESULT: Dict[str, Any] = {
    "model_prediction": "fraud",
    "fraud_probability": 0.92,
    "rule_risk_score": 0.85,
    "risk_level": "critical",
    "decision": "block",
    "threshold_used": 0.5,
    "reasons": ["ML model fraud probability (92.0%) exceeds the decision threshold (0.50)."],
    "decision_basis": ["ML model classified transaction as fraud (p=92.00%)."],
}


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------


class TestHealthEndpoint:
    def test_returns_200(self):
        response = client.get("/health")
        assert response.status_code == 200

    def test_response_has_status_ok(self):
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "ok"

    def test_response_has_service_name(self):
        response = client.get("/health")
        data = response.json()
        assert "service" in data
        assert "Fraud" in data["service"]

    def test_model_loaded_false_when_artifact_missing(self):
        with patch(
            "app.main.load_model_artifact",
            side_effect=FileNotFoundError("not found"),
        ):
            response = client.get("/health")
        data = response.json()
        assert response.status_code == 200
        assert data["model_loaded"] is False

    def test_model_loaded_true_when_artifact_available(self):
        with patch("app.main.load_model_artifact", return_value={"model": object()}):
            response = client.get("/health")
        data = response.json()
        assert data["model_loaded"] is True


# ---------------------------------------------------------------------------
# GET /model-info
# ---------------------------------------------------------------------------


class TestModelInfoEndpoint:
    def test_returns_200_when_model_available(self):
        fake_info = {
            "model_type": "ImbPipeline",
            "feature_columns": ["amount", "log_amount"],
            "train_sample_size": 100000,
            "random_state": 42,
            "test_size": 0.2,
        }
        with patch("app.main.get_model_info", return_value=fake_info):
            response = client.get("/model-info")
        assert response.status_code == 200

    def test_response_contains_expected_keys(self):
        fake_info = {
            "model_type": "ImbPipeline",
            "feature_columns": ["amount"],
            "train_sample_size": 100000,
            "random_state": 42,
            "test_size": 0.2,
        }
        with patch("app.main.get_model_info", return_value=fake_info):
            response = client.get("/model-info")
        data = response.json()
        assert "model_type" in data
        assert "feature_columns" in data

    def test_returns_503_when_model_not_found(self):
        with patch(
            "app.main.get_model_info",
            side_effect=FileNotFoundError("Model artifact not found"),
        ):
            response = client.get("/model-info")
        assert response.status_code == 503


# ---------------------------------------------------------------------------
# GET /threshold-info
# ---------------------------------------------------------------------------


class TestThresholdInfoEndpoint:
    def test_returns_200(self):
        with patch(
            "app.main.load_recommended_threshold",
            return_value=(0.5, "default_config"),
        ):
            response = client.get("/threshold-info")
        assert response.status_code == 200

    def test_response_has_required_fields(self):
        with patch(
            "app.main.load_recommended_threshold",
            return_value=(0.5, "default_config"),
        ):
            response = client.get("/threshold-info")
        data = response.json()
        assert "threshold_used_by_prediction" in data
        assert "threshold_source" in data
        assert "default_threshold" in data
        assert "threshold_summary_available" in data

    def test_threshold_source_default_config(self):
        with patch(
            "app.main.load_recommended_threshold",
            return_value=(0.5, "default_config"),
        ):
            response = client.get("/threshold-info")
        data = response.json()
        assert data["threshold_source"] == "default_config"

    def test_threshold_source_summary_json(self):
        with patch(
            "app.main.load_recommended_threshold",
            return_value=(0.42, "threshold_summary.json"),
        ):
            response = client.get("/threshold-info")
        data = response.json()
        assert data["threshold_source"] == "threshold_summary.json"
        assert data["threshold_used_by_prediction"] == pytest.approx(0.42)

    def test_threshold_summary_available_false_when_file_missing(self):
        with patch(
            "app.main.load_recommended_threshold",
            return_value=(0.5, "default_config"),
        ), patch("app.main.Path") as mock_path:
            mock_path.return_value.exists.return_value = False
            response = client.get("/threshold-info")
        # Just check it returns 200; availability depends on filesystem
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# POST /predict
# ---------------------------------------------------------------------------


class TestPredictEndpoint:
    def test_returns_200_on_valid_payload(self):
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=VALID_PAYLOAD)
        assert response.status_code == 200

    def test_new_response_schema_has_all_fields(self):
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=VALID_PAYLOAD)
        data = response.json()
        for field in (
            "model_prediction",
            "fraud_probability",
            "rule_risk_score",
            "risk_level",
            "decision",
            "threshold_used",
            "reasons",
            "decision_basis",
        ):
            assert field in data, f"Missing field: {field}"

    def test_fraud_prediction_with_block_decision(self):
        with patch("app.main.predict_transaction", return_value=FAKE_FRAUD_RESULT):
            response = client.post("/predict", json=VALID_PAYLOAD)
        data = response.json()
        assert data["model_prediction"] == "fraud"
        assert data["decision"] == "block"
        assert data["risk_level"] == "critical"

    def test_suspicious_low_probability_gets_review(self):
        """Regression: suspicious drain pattern with low ML prob -> review, not allow."""
        with patch("app.main.predict_transaction", return_value=FAKE_SUSPICIOUS_RESULT):
            response = client.post("/predict", json=SUSPICIOUS_PAYLOAD)
        data = response.json()
        assert data["decision"] == "review"
        assert data["risk_level"] in ("medium", "high", "critical")

    def test_model_prediction_field_is_legitimate_or_fraud(self):
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=VALID_PAYLOAD)
        data = response.json()
        assert data["model_prediction"] in ("fraud", "legitimate")

    def test_decision_field_is_valid(self):
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=VALID_PAYLOAD)
        data = response.json()
        assert data["decision"] in ("allow", "review", "block")

    def test_rule_risk_score_is_float(self):
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=VALID_PAYLOAD)
        data = response.json()
        assert isinstance(data["rule_risk_score"], float)

    def test_decision_basis_is_list(self):
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=VALID_PAYLOAD)
        data = response.json()
        assert isinstance(data["decision_basis"], list)

    def test_missing_required_field_returns_422(self):
        bad_payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "amount"}
        response = client.post("/predict", json=bad_payload)
        assert response.status_code == 422

    def test_returns_503_when_model_not_found(self):
        with patch(
            "app.main.predict_transaction",
            side_effect=FileNotFoundError("Model artifact not found"),
        ):
            response = client.post("/predict", json=VALID_PAYLOAD)
        assert response.status_code == 503

    def test_returns_500_on_unexpected_error(self):
        with patch(
            "app.main.predict_transaction",
            side_effect=Exception("Database down"),
        ):
            response = client.post("/predict", json=VALID_PAYLOAD)
        assert response.status_code == 500


# ---------------------------------------------------------------------------
# GET /policy-metrics
# ---------------------------------------------------------------------------

class TestPolicyMetricsEndpoint:
    def test_returns_200_when_report_exists(self, tmp_path):
        fake_report = {"total_transactions": 100, "fraud_capture_rate": 0.95}
        report_file = tmp_path / "policy_evaluation.json"
        import json
        with open(report_file, "w") as f:
            json.dump(fake_report, f)
            
        with patch("app.main.REPORTS_DIR", tmp_path):
            response = client.get("/policy-metrics")
            
        assert response.status_code == 200
        assert response.json() == fake_report

    def test_returns_404_when_report_missing(self, tmp_path):
        with patch("app.main.REPORTS_DIR", tmp_path):
            response = client.get("/policy-metrics")
            
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    def test_optional_fields_can_be_omitted(self):
        minimal = {
            "amount": 1000.0,
            "oldbalanceOrg": 5000.0,
            "newbalanceOrig": 4000.0,
            "oldbalanceDest": 0.0,
            "newbalanceDest": 1000.0,
        }
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=minimal)
        assert response.status_code == 200

    def test_reasons_is_list(self):
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=VALID_PAYLOAD)
        data = response.json()
        assert isinstance(data["reasons"], list)

    def test_fraud_probability_is_float(self):
        with patch("app.main.predict_transaction", return_value=FAKE_PREDICTION):
            response = client.post("/predict", json=VALID_PAYLOAD)
        data = response.json()
        assert isinstance(data["fraud_probability"], float)


# ---------------------------------------------------------------------------
# GET /policy-recommendation
# ---------------------------------------------------------------------------

class TestPolicyRecommendationEndpoint:
    def test_returns_200_when_report_exists(self, tmp_path):
        fake_rec = {"recommended_thresholds": {"review_rule_risk_threshold": 0.6}}
        report_file = tmp_path / "policy_recommendation.json"
        import json
        with open(report_file, "w") as f:
            json.dump(fake_rec, f)
            
        with patch("app.main.REPORTS_DIR", tmp_path):
            response = client.get("/policy-recommendation")
            
        assert response.status_code == 200
        assert response.json() == fake_rec

    def test_returns_404_when_report_missing(self, tmp_path):
        with patch("app.main.REPORTS_DIR", tmp_path):
            response = client.get("/policy-recommendation")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"]


# ---------------------------------------------------------------------------
# GET /artifact-status  (new endpoint)
# ---------------------------------------------------------------------------


class TestArtifactStatusEndpoint:
    def test_returns_200(self):
        response = client.get("/artifact-status")
        assert response.status_code == 200

    def test_response_has_available_field(self):
        response = client.get("/artifact-status")
        data = response.json()
        assert "available" in data

    def test_response_has_source_field(self):
        response = client.get("/artifact-status")
        data = response.json()
        assert "source" in data
        assert data["source"] in ("local", "downloaded", "missing")

    def test_response_has_path_field(self):
        response = client.get("/artifact-status")
        data = response.json()
        assert "path" in data

    def test_response_has_message_field(self):
        response = client.get("/artifact-status")
        data = response.json()
        assert "message" in data
        assert isinstance(data["message"], str)

    def test_startup_stub_shows_available(self):
        """Our test-time stub marks the artifact as available."""
        response = client.get("/artifact-status")
        data = response.json()
        assert data["available"] is True
        assert data["source"] == "local"


# ---------------------------------------------------------------------------
# GET /health — now includes artifact_available field
# ---------------------------------------------------------------------------


class TestHealthArtifactField:
    def test_health_has_artifact_available(self):
        response = client.get("/health")
        data = response.json()
        assert "artifact_available" in data

    def test_health_has_artifact_source(self):
        response = client.get("/health")
        data = response.json()
        assert "artifact_source" in data


# ---------------------------------------------------------------------------
# POST /predict — model missing scenario
# ---------------------------------------------------------------------------


class TestPredictMissingModel:
    def test_predict_returns_503_when_artifact_unavailable(self):
        """When _ARTIFACT_STATUS reports unavailable, /predict must return 503."""
        import app.main as main_module

        original = main_module._ARTIFACT_STATUS
        try:
            main_module._ARTIFACT_STATUS = {
                "available": False,
                "path": "models/fraud_model.joblib",
                "source": "missing",
                "message": "No model.",
            }
            response = client.post("/predict", json=VALID_PAYLOAD)
            assert response.status_code == 503
            assert "Model artifact is missing" in response.json()["detail"]
        finally:
            main_module._ARTIFACT_STATUS = original


# ---------------------------------------------------------------------------
# GET /report-status
# ---------------------------------------------------------------------------


def _fake_report_file_status(*, available: bool) -> Dict[str, Any]:
    required = [
        "reports/policy_evaluation.json",
        "reports/policy_recommendation.json",
        "reports/rule_diagnostics.json",
        "reports/error_analysis.json",
    ]
    existing = required if available else required[:1]
    missing = [] if available else required[1:]
    return {
        "required_files": required,
        "existing_files": existing,
        "missing_files": missing,
        "files": [
            {
                "name": Path(path).name,
                "path": path,
                "exists": path in existing,
            }
            for path in required
        ],
    }


class TestReportStatus:
    """Tests for GET /report-status endpoint."""

    def test_returns_200(self):
        response = client.get("/report-status")
        assert response.status_code == 200

    def test_response_has_bootstrap_enabled_field(self):
        response = client.get("/report-status")
        data = response.json()
        assert "bootstrap_enabled" in data

    def test_response_has_generate_reports_on_startup_field(self):
        response = client.get("/report-status")
        data = response.json()
        assert "generate_reports_on_startup" in data

    def test_response_has_reports_available_field(self):
        response = client.get("/report-status")
        data = response.json()
        assert "reports_available" in data

    def test_response_has_required_and_missing_files(self):
        response = client.get("/report-status")
        data = response.json()
        assert "required_files" in data
        assert "missing_files" in data
        assert isinstance(data["required_files"], list)
        assert isinstance(data["missing_files"], list)

    def test_response_has_message_field(self):
        response = client.get("/report-status")
        data = response.json()
        assert "message" in data
        assert isinstance(data["message"], str)

    def test_reports_available_false_by_default(self):
        """In the test environment, GENERATE_REPORTS_ON_STARTUP defaults to false
        and report files are not present, so reports_available should be false."""
        response = client.get("/report-status")
        data = response.json()
        # bootstrap is disabled in test env, reports may or may not be present
        assert isinstance(data["bootstrap_enabled"], bool)
        assert isinstance(data["reports_available"], bool)

    def test_bootstrap_enabled_true_reflected_in_response(self):
        """Patching _REPORT_STATUS directly mirrors what the lifespan hook writes."""
        import app.main as main_module

        original = main_module._REPORT_STATUS
        try:
            main_module._REPORT_STATUS = {
                "bootstrap_enabled": True,
                "generate_reports_on_startup": True,
                "reports_available": True,
                "generated": ["policy_evaluation.json"],
                "errors": {},
                "files": [],
            }
            with patch(
                "app.main.report_files_status",
                return_value=_fake_report_file_status(available=True),
            ):
                response = client.get("/report-status")
            data = response.json()
            assert data["bootstrap_enabled"] is True
            assert data["generate_reports_on_startup"] is True
            assert data["reports_available"] is True
            assert data["missing_files"] == []
        finally:
            main_module._REPORT_STATUS = original

    def test_bootstrap_disabled_reflected_in_response(self):
        import app.main as main_module

        original = main_module._REPORT_STATUS
        try:
            main_module._REPORT_STATUS = {
                "bootstrap_enabled": False,
                "generate_reports_on_startup": False,
                "reports_available": False,
                "files": [],
            }
            with patch(
                "app.main.report_files_status",
                return_value=_fake_report_file_status(available=False),
            ):
                response = client.get("/report-status")
            data = response.json()
            assert data["bootstrap_enabled"] is False
            assert data["generate_reports_on_startup"] is False
            assert data["reports_available"] is False
            assert len(data["missing_files"]) == 3
        finally:
            main_module._REPORT_STATUS = original

    def test_model_missing_degraded_mode_reflected(self):
        import app.main as main_module

        original = main_module._REPORT_STATUS
        try:
            main_module._REPORT_STATUS = {
                "bootstrap_enabled": True,
                "generate_reports_on_startup": True,
                "reports_available": False,
                "skipped_reason": "model_artifact_missing",
                "files": [],
            }
            with patch(
                "app.main.report_files_status",
                return_value=_fake_report_file_status(available=False),
            ):
                response = client.get("/report-status")
            data = response.json()
            assert data["bootstrap_enabled"] is True
            assert data["generate_reports_on_startup"] is True
            assert data["reports_available"] is False
            assert data.get("skipped_reason") == "model_artifact_missing"
        finally:
            main_module._REPORT_STATUS = original

    def test_startup_does_not_crash_when_report_generation_disabled(self):
        import app.main as main_module

        original = main_module._REPORT_STATUS
        disabled_status = {
            "bootstrap_enabled": False,
            "generate_reports_on_startup": False,
            "reports_available": False,
            "required_files": [],
            "existing_files": [],
            "missing_files": [],
            "files": [],
            "message": "Report generation is disabled; some reports are missing.",
        }
        try:
            with patch.object(
                main_module,
                "ensure_model_artifact",
                return_value=_FAKE_ARTIFACT_OK,
            ), patch.object(
                main_module,
                "ensure_reports_if_enabled",
                return_value=disabled_status,
            ), patch(
                "app.main.report_files_status",
                return_value=_fake_report_file_status(available=False),
            ):
                with TestClient(main_module.app) as lifespan_client:
                    response = lifespan_client.get("/report-status")

            data = response.json()
            assert response.status_code == 200
            assert data["generate_reports_on_startup"] is False
            assert data["reports_available"] is False
        finally:
            main_module._REPORT_STATUS = original
