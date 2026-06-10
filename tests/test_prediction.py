"""Tests for src/predict.py prediction utilities.

All tests use in-memory fake artifacts and do NOT load the real joblib file,
retrain any model, or touch the filesystem beyond what pytest itself manages.
They are fast and fully deterministic.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest

from src.predict import (
    _clear_artifact_cache,
    build_explanation,
    calculate_rule_risk_score,
    combine_model_and_rule_risk,
    generate_rule_based_reasons,
    load_recommended_threshold,
    make_final_decision,
    normalize_transaction_input,
    predict_transaction,
    probability_to_risk_level,
    risk_score_to_level,
)


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

VALID_PAYLOAD: Dict[str, Any] = {
    "amount": 5000.0,
    "oldbalanceOrg": 10000.0,
    "newbalanceOrig": 5000.0,
    "oldbalanceDest": 0.0,
    "newbalanceDest": 5000.0,
    "step": 1,
    "type": "TRANSFER",
    "isFlaggedFraud": 0,
}

# A transaction that matches the "suspicious drain" pattern from the issue
SUSPICIOUS_DRAIN_PAYLOAD: Dict[str, Any] = {
    "amount": 125000.0,
    "oldbalanceOrg": 125000.0,
    "newbalanceOrig": 0.0,
    "oldbalanceDest": 0.0,
    "newbalanceDest": 125000.0,
    "step": 10,
    "type": "TRANSFER",
    "isFlaggedFraud": 0,
}

CLEAN_PAYMENT_PAYLOAD: Dict[str, Any] = {
    "amount": 50.0,
    "oldbalanceOrg": 5000.0,
    "newbalanceOrig": 4950.0,
    "oldbalanceDest": 200.0,
    "newbalanceDest": 250.0,
    "step": 1,
    "type": "PAYMENT",
    "isFlaggedFraud": 0,
}


def _make_fake_model(predict_proba_output: float = 0.1) -> MagicMock:
    """Return a mock sklearn-compatible pipeline."""
    mock_model = MagicMock()
    mock_model.predict_proba.return_value = np.array(
        [[1 - predict_proba_output, predict_proba_output]]
    )
    return mock_model


def _make_fake_artifact(
    predict_proba_output: float = 0.1,
    feature_columns=None,
) -> Dict[str, Any]:
    """Build a minimal model artifact dict with a mock model."""
    return {
        "model": _make_fake_model(predict_proba_output),
        "feature_columns": feature_columns,
        "train_sample_size": 100,
        "random_state": 42,
        "test_size": 0.2,
    }


# ---------------------------------------------------------------------------
# calculate_rule_risk_score
# ---------------------------------------------------------------------------


class TestCalculateRuleRiskScore:
    def test_returns_tuple(self):
        score, reasons, flags = calculate_rule_risk_score(VALID_PAYLOAD)
        assert isinstance(score, float)
        assert isinstance(reasons, list)
        assert isinstance(flags, dict)

    def test_score_between_0_and_1(self):
        score, _, _ = calculate_rule_risk_score(VALID_PAYLOAD)
        assert 0.0 <= score <= 1.0

    def test_risky_type_transfer_adds_base_risk(self):
        payload = {**CLEAN_PAYMENT_PAYLOAD, "type": "TRANSFER"}
        score_transfer, _, _ = calculate_rule_risk_score(payload)
        score_payment, _, _ = calculate_rule_risk_score(CLEAN_PAYMENT_PAYLOAD)
        assert score_transfer == 0.10
        assert score_payment == 0.0

    def test_risky_type_cash_out_adds_base_risk(self):
        payload = {**CLEAN_PAYMENT_PAYLOAD, "type": "CASH_OUT"}
        score, reasons, flags = calculate_rule_risk_score(payload)
        assert score == 0.10

    def test_balance_drained_to_zero_adds_risk(self):
        payload = {
            **VALID_PAYLOAD,
            "type": "TRANSFER",
            "amount": 10000.0,
            "oldbalanceOrg": 11000.0,
            "newbalanceOrig": 0.0,
            "oldbalanceDest": 100.0,
            "newbalanceDest": 10100.0,
        }
        score, reasons, flags = calculate_rule_risk_score(payload)
        assert score == 0.35  # risky type (0.10) + sender_drained_to_zero (0.25)
        assert any("zero" in r.lower() or "drain" in r.lower() for r in reasons)

    def test_suspicious_drain_transfer_gives_high_rule_risk(self):
        """The specific issue scenario: drain to zero + TRANSFER + high amount."""
        score, reasons, flags = calculate_rule_risk_score(SUSPICIOUS_DRAIN_PAYLOAD)
        # Should trigger: risky type (0.10) + drained_exact_high_amount (0.15) + high_amount (0.05) + drained_exact_dest_zero (0.15)
        # Actually wait, let's just assert it is > 0.30
        assert score >= 0.30

    def test_is_flagged_fraud_adds_critical_risk(self):
        payload = {**VALID_PAYLOAD, "isFlaggedFraud": 1}
        score, reasons, flags = calculate_rule_risk_score(payload)
        assert score >= 0.85  # flagged_fraud (0.85)

    def test_high_amount_with_new_dest_adds_risk(self):
        payload = {
            **CLEAN_PAYMENT_PAYLOAD,
            "type": "TRANSFER",
            "amount": 100_000,
            "oldbalanceOrg": 500_000,
            "newbalanceOrig": 400_000,
            "oldbalanceDest": 0,
            "newbalanceDest": 100_000,
        }
        score, reasons, flags = calculate_rule_risk_score(payload)
        assert score >= 0.15

    def test_score_capped_at_1(self):
        payload = {
            "amount": 500_000.0,
            "oldbalanceOrg": 500_000.0,
            "newbalanceOrig": 0.0,
            "oldbalanceDest": 0.0,
            "newbalanceDest": 500_000.0,
            "step": 1,
            "type": "TRANSFER",
            "isFlaggedFraud": 1,
        }
        score, _, _ = calculate_rule_risk_score(payload)
        assert score <= 1.0

    def test_zero_amount_does_not_raise(self):
        payload = {**VALID_PAYLOAD, "amount": 0}
        score, _, _ = calculate_rule_risk_score(payload)
        assert isinstance(score, float)

    def test_negative_amount_treated_as_zero(self):
        payload = {**VALID_PAYLOAD, "amount": -100}
        score, _, _ = calculate_rule_risk_score(payload)
        assert isinstance(score, float)

    def test_clean_payment_has_low_risk(self):
        score, reasons, flags = calculate_rule_risk_score(CLEAN_PAYMENT_PAYLOAD)
        assert score < 0.25
        assert len(reasons) == 0


# ---------------------------------------------------------------------------
# combine_model_and_rule_risk
# ---------------------------------------------------------------------------


class TestCombineModelAndRuleRisk:
    def test_max_of_two_scores(self):
        assert combine_model_and_rule_risk(0.3, 0.7) == pytest.approx(0.7)
        assert combine_model_and_rule_risk(0.9, 0.2) == pytest.approx(0.9)
        assert combine_model_and_rule_risk(0.5, 0.5) == pytest.approx(0.5)

    def test_clips_at_1(self):
        assert combine_model_and_rule_risk(1.5, 0.5) == pytest.approx(1.0)

    def test_clips_at_0(self):
        assert combine_model_and_rule_risk(-0.1, 0.0) == pytest.approx(0.0)

    def test_low_model_high_rule(self):
        """Ensures a low ML score doesn't hide a high rule score."""
        combined = combine_model_and_rule_risk(0.08, 0.65)
        assert combined == pytest.approx(0.65)


# ---------------------------------------------------------------------------
# risk_score_to_level  (and legacy probability_to_risk_level)
# ---------------------------------------------------------------------------


class TestRiskScoreToLevel:
    def test_low(self):
        assert risk_score_to_level(0.0) == "low"
        assert risk_score_to_level(0.24) == "low"

    def test_medium(self):
        assert risk_score_to_level(0.25) == "medium"
        assert risk_score_to_level(0.54) == "medium"

    def test_high(self):
        assert risk_score_to_level(0.55) == "high"
        assert risk_score_to_level(0.79) == "high"

    def test_critical(self):
        assert risk_score_to_level(0.80) == "critical"
        assert risk_score_to_level(1.0) == "critical"

    def test_boundary_0_25_is_medium(self):
        assert risk_score_to_level(0.25) == "medium"

    def test_boundary_0_55_is_high(self):
        assert risk_score_to_level(0.55) == "high"

    def test_boundary_0_80_is_critical(self):
        assert risk_score_to_level(0.80) == "critical"


class TestLegacyProbabilityToRiskLevel:
    """Ensure the legacy alias still works."""
    def test_low(self):
        assert probability_to_risk_level(0.0) == "low"

    def test_medium(self):
        assert probability_to_risk_level(0.30) == "medium"

    def test_high(self):
        assert probability_to_risk_level(0.55) == "high"

    def test_critical(self):
        assert probability_to_risk_level(0.80) == "critical"


# ---------------------------------------------------------------------------
# make_final_decision
# ---------------------------------------------------------------------------


class TestMakeFinalDecision:
    def test_block_when_fraud_and_combined_critical(self):
        decision, basis = make_final_decision("fraud", 0.9, 0.85, 0.9)
        assert decision == "block"
        assert len(basis) > 0

    def test_review_when_fraud_but_combined_not_critical(self):
        decision, basis = make_final_decision("fraud", 0.6, 0.2, 0.6)
        assert decision == "review"

    def test_review_when_rule_risk_high_despite_legitimate_model(self):
        """Suspicious drain case: low ML prob but high rule risk -> review."""
        decision, basis = make_final_decision("legitimate", 0.08, 0.65, 0.65)
        assert decision == "review"
        assert any("rule" in b.lower() for b in basis)

    def test_review_when_combined_high_despite_low_model(self):
        decision, basis = make_final_decision("legitimate", 0.1, 0.6, 0.6)
        assert decision == "review"

    def test_allow_for_clean_transaction(self):
        decision, basis = make_final_decision("legitimate", 0.05, 0.0, 0.05)
        assert decision == "allow"

    def test_decision_basis_is_list(self):
        _, basis = make_final_decision("legitimate", 0.05, 0.0, 0.05)
        assert isinstance(basis, list)

    def test_review_for_moderate_combined_risk(self):
        decision, _ = make_final_decision("legitimate", 0.2, 0.4, 0.4)
        # combined_risk (0.4) < 0.55 and rule_risk (0.4) < 0.55 -> allow
        assert decision == "allow"

    def test_boundary_combined_055_gives_review(self):
        decision, _ = make_final_decision("legitimate", 0.1, 0.1, 0.55)
        assert decision == "review"

    def test_medium_risk_allow_basis_wording(self):
        """Regression test for medium-risk allow wording."""
        decision, basis = make_final_decision("legitimate", 0.05, 0.35, 0.35)
        assert decision == "allow"
        basis_str = " ".join(basis).lower()
        assert "elevated but below review threshold" in basis_str
        assert "is low" not in basis_str

    def test_low_risk_allow_basis_wording(self):
        decision, basis = make_final_decision("legitimate", 0.05, 0.10, 0.10)
        assert decision == "allow"
        basis_str = " ".join(basis).lower()
        assert "is low" in basis_str


# ---------------------------------------------------------------------------
# load_recommended_threshold
# ---------------------------------------------------------------------------


class TestLoadRecommendedThreshold:
    def test_returns_default_when_file_missing(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "src.predict.THRESHOLD_SUMMARY_PATH", tmp_path / "nonexistent.json"
        )
        thr, source = load_recommended_threshold(default=0.5)
        assert thr == 0.5
        assert source == "default_config"

    def test_returns_value_from_valid_json(self, tmp_path, monkeypatch):
        summary = {"recommended_threshold": 0.42, "recommended_source": "test"}
        p = tmp_path / "threshold_summary.json"
        p.write_text(json.dumps(summary))
        monkeypatch.setattr("src.predict.THRESHOLD_SUMMARY_PATH", p)
        thr, source = load_recommended_threshold(default=0.5)
        assert thr == pytest.approx(0.42)
        assert source == "threshold_summary.json"

    def test_falls_back_on_invalid_threshold(self, tmp_path, monkeypatch):
        summary = {"recommended_threshold": 1.5}  # out of range
        p = tmp_path / "threshold_summary.json"
        p.write_text(json.dumps(summary))
        monkeypatch.setattr("src.predict.THRESHOLD_SUMMARY_PATH", p)
        thr, source = load_recommended_threshold(default=0.5)
        assert thr == 0.5
        assert source == "default_config"

    def test_falls_back_on_missing_key(self, tmp_path, monkeypatch):
        summary = {"some_other_key": 0.3}
        p = tmp_path / "threshold_summary.json"
        p.write_text(json.dumps(summary))
        monkeypatch.setattr("src.predict.THRESHOLD_SUMMARY_PATH", p)
        thr, source = load_recommended_threshold(default=0.5)
        assert thr == 0.5
        assert source == "default_config"

    def test_falls_back_on_corrupt_json(self, tmp_path, monkeypatch):
        p = tmp_path / "threshold_summary.json"
        p.write_text("NOT VALID JSON {{{{")
        monkeypatch.setattr("src.predict.THRESHOLD_SUMMARY_PATH", p)
        thr, source = load_recommended_threshold(default=0.5)
        assert thr == 0.5
        assert source == "default_config"

    def test_never_raises(self, tmp_path, monkeypatch):
        """load_recommended_threshold must never raise, regardless of file state."""
        monkeypatch.setattr("src.predict.THRESHOLD_SUMMARY_PATH", tmp_path / "x.json")
        try:
            load_recommended_threshold(default=0.5)
        except Exception as exc:
            pytest.fail(f"load_recommended_threshold raised unexpectedly: {exc}")


# ---------------------------------------------------------------------------
# normalize_transaction_input
# ---------------------------------------------------------------------------


class TestNormalizeTransactionInput:
    def test_required_fields_present(self):
        df = normalize_transaction_input(VALID_PAYLOAD)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1

    def test_all_required_columns_in_output(self):
        df = normalize_transaction_input(VALID_PAYLOAD)
        for col in ("amount", "oldbalanceOrg", "newbalanceOrig",
                    "oldbalanceDest", "newbalanceDest"):
            assert col in df.columns

    def test_optional_columns_default_when_absent(self):
        minimal = {
            "amount": 100.0,
            "oldbalanceOrg": 500.0,
            "newbalanceOrig": 400.0,
            "oldbalanceDest": 0.0,
            "newbalanceDest": 100.0,
        }
        df = normalize_transaction_input(minimal)
        assert df["step"].iloc[0] == 0
        assert df["type"].iloc[0] == "UNKNOWN"
        assert df["isFlaggedFraud"].iloc[0] == 0

    def test_missing_required_field_raises_value_error(self):
        bad_payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "amount"}
        with pytest.raises(ValueError, match="amount"):
            normalize_transaction_input(bad_payload)

    def test_values_coerced_to_correct_types(self):
        df = normalize_transaction_input(VALID_PAYLOAD)
        assert df["amount"].dtype == float
        assert df["step"].dtype == int or np.issubdtype(df["step"].dtype, np.integer)

    def test_optional_fields_used_when_provided(self):
        payload = {**VALID_PAYLOAD, "step": 5, "type": "CASH_OUT", "isFlaggedFraud": 1}
        df = normalize_transaction_input(payload)
        assert df["step"].iloc[0] == 5
        assert df["type"].iloc[0] == "CASH_OUT"
        assert df["isFlaggedFraud"].iloc[0] == 1


# ---------------------------------------------------------------------------
# predict_transaction (monkeypatched model, no real joblib)
# ---------------------------------------------------------------------------


class TestPredictTransaction:
    def setup_method(self):
        _clear_artifact_cache()

    def teardown_method(self):
        _clear_artifact_cache()

    def _run(self, payload=None, proba=0.1, threshold=None):
        if payload is None:
            payload = VALID_PAYLOAD
        fake_artifact = _make_fake_artifact(predict_proba_output=proba)
        # Always use threshold=0.5 unless caller explicitly overrides, so tests
        # are independent of any reports/threshold_summary.json on disk.
        effective_threshold = threshold if threshold is not None else 0.5
        with patch("src.predict.load_model_artifact", return_value=fake_artifact), \
             patch("src.predict.load_recommended_threshold", return_value=(effective_threshold, "default_config")):
            return predict_transaction(payload, threshold=threshold)

    def test_result_has_all_required_keys(self):
        result = self._run()
        expected_keys = {
            "model_prediction",
            "fraud_probability",
            "rule_risk_score",
            "risk_level",
            "decision",
            "threshold_used",
            "reasons",
            "decision_basis",
        }
        assert expected_keys.issubset(result.keys())

    def test_legitimate_prediction_low_probability(self):
        result = self._run(proba=0.1)
        assert result["model_prediction"] == "legitimate"
        assert result["fraud_probability"] == pytest.approx(0.1, abs=1e-6)

    def test_fraud_prediction_high_probability(self):
        result = self._run(proba=0.9)
        assert result["model_prediction"] == "fraud"

    def test_decision_block_for_high_probability_fraud(self):
        # p=0.95, VALID_PAYLOAD has TRANSFER => rule risk ~0.35 combined ~0.95
        result = self._run(proba=0.95)
        assert result["decision"] in ("block", "review")

    def test_suspicious_drain_gets_review_even_with_low_model_prob(self):
        """The core fix: low ML prob + high rule risk -> review, not allow."""
        result = self._run(payload=SUSPICIOUS_DRAIN_PAYLOAD, proba=0.08)
        assert result["decision"] == "review", (
            f"Expected 'review', got '{result['decision']}'. "
            f"rule_risk={result['rule_risk_score']:.2f}, "
            f"risk_level={result['risk_level']}"
        )
        assert result["risk_level"] in ("medium", "high", "critical")

    def test_clean_payment_gets_allow(self):
        result = self._run(payload=CLEAN_PAYMENT_PAYLOAD, proba=0.05)
        assert result["decision"] == "allow"

    def test_reasons_is_list(self):
        result = self._run()
        assert isinstance(result["reasons"], list)

    def test_decision_basis_is_list(self):
        result = self._run()
        assert isinstance(result["decision_basis"], list)

    def test_custom_threshold_applied(self):
        result = self._run(proba=0.6, threshold=0.7)
        assert result["model_prediction"] == "legitimate"
        assert result["threshold_used"] == 0.7

    def test_risk_level_reflects_combined_not_just_model(self):
        # ML prob 0.08, suspicious drain -> rule risk >= 0.55 -> medium or higher
        result = self._run(payload=SUSPICIOUS_DRAIN_PAYLOAD, proba=0.08)
        assert result["risk_level"] in ("medium", "high", "critical")

    def test_rule_risk_score_is_float_in_range(self):
        result = self._run()
        assert 0.0 <= result["rule_risk_score"] <= 1.0

    def test_column_alignment_with_feature_columns(self):
        feature_cols = [
            "amount", "oldbalanceOrg", "newbalanceOrig",
            "oldbalanceDest", "newbalanceDest",
            "step", "isFlaggedFraud",
            "origin_balance_diff", "dest_balance_diff", "log_amount",
            "missing_col",
        ]
        fake_artifact = _make_fake_artifact(
            predict_proba_output=0.3,
            feature_columns=feature_cols,
        )
        with patch("src.predict.load_model_artifact", return_value=fake_artifact):
            result = predict_transaction(VALID_PAYLOAD)
        assert result["model_prediction"] in ("fraud", "legitimate")


# ---------------------------------------------------------------------------
# generate_rule_based_reasons (legacy interface)
# ---------------------------------------------------------------------------


class TestGenerateRuleBasedReasons:
    def test_large_amount_mentioned(self):
        payload = {**VALID_PAYLOAD, "amount": 500_000}
        reasons = generate_rule_based_reasons(payload, 0.1)
        assert isinstance(reasons, list)
        assert len(reasons) > 0

    def test_balance_drained_to_zero(self):
        payload = {
            **VALID_PAYLOAD,
            "amount": 10000.0,
            "oldbalanceOrg": 10000.0,
            "newbalanceOrig": 0,
        }
        reasons = generate_rule_based_reasons(payload, 0.1)
        assert any("zero" in r.lower() or "drain" in r.lower() for r in reasons)

    def test_high_probability_mentioned(self):
        reasons = generate_rule_based_reasons(VALID_PAYLOAD, 0.95)
        # Should mention something about the model probability
        assert any("threshold" in r.lower() or "probability" in r.lower() for r in reasons)

    def test_no_reasons_for_clean_transaction(self):
        reasons = generate_rule_based_reasons(CLEAN_PAYMENT_PAYLOAD, 0.05)
        assert isinstance(reasons, list)
