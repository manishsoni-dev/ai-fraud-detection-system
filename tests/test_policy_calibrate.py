"""Tests for policy calibration and threshold overrides."""

import json
from pathlib import Path
from typing import Any, Dict

import pytest

from src.policy_calibrate import (
    compute_policy_metrics,
    simulate_policy_from_scores,
    score_policy,
    recommend_policy,
)
from src.predict import (
    make_final_decision,
    load_policy_recommendation,
)
from src.config import (
    REVIEW_RULE_RISK_THRESHOLD,
    REVIEW_COMBINED_RISK_THRESHOLD,
    BLOCK_COMBINED_RISK_THRESHOLD,
)
import pandas as pd

def test_make_final_decision_with_overrides():
    """Test that make_final_decision respects override thresholds."""
    
    # 1) Rule alone overrides
    # fraud_probability = 0.1, rule = 0.50, combined = 0.50
    # Normally 0.50 rule is "allow" (default 0.55)
    decision, _ = make_final_decision("legitimate", 0.1, 0.50, 0.50)
    assert decision == "allow"
    
    # With override 0.40, it should review
    decision, _ = make_final_decision(
        "legitimate", 0.1, 0.50, 0.50,
        review_rule_risk_threshold=0.40
    )
    assert decision == "review"

    # 2) Block combined overrides
    # fraud_probability = 0.9, rule = 0.50, combined = 0.90
    # Normally block (default block is 0.80)
    decision, _ = make_final_decision("fraud", 0.9, 0.50, 0.90)
    assert decision == "block"
    
    # With override 0.95, it should just review
    decision, _ = make_final_decision(
        "fraud", 0.9, 0.50, 0.90,
        block_combined_risk_threshold=0.95
    )
    assert decision == "review"


def test_load_policy_recommendation_missing(monkeypatch, tmp_path):
    """Test load_policy_recommendation when file is missing."""
    import src.predict as predict_mod
    monkeypatch.setattr(predict_mod, "POLICY_RECOMMENDATION_PATH", tmp_path / "missing.json")
    
    thresholds = load_policy_recommendation()
    assert thresholds["review_rule_risk_threshold"] == REVIEW_RULE_RISK_THRESHOLD
    assert thresholds["block_combined_risk_threshold"] == BLOCK_COMBINED_RISK_THRESHOLD


def test_load_policy_recommendation_valid(monkeypatch, tmp_path):
    """Test load_policy_recommendation with valid file."""
    import src.predict as predict_mod
    p = tmp_path / "rec.json"
    p.write_text(json.dumps({
        "recommended_thresholds": {
            "review_rule_risk_threshold": 0.42,
            "review_combined_risk_threshold": 0.43,
            "block_combined_risk_threshold": 0.99
        }
    }))
    monkeypatch.setattr(predict_mod, "POLICY_RECOMMENDATION_PATH", p)
    
    thresholds = load_policy_recommendation()
    assert thresholds["review_rule_risk_threshold"] == 0.42
    assert thresholds["review_combined_risk_threshold"] == 0.43
    assert thresholds["block_combined_risk_threshold"] == 0.99


def test_compute_policy_metrics():
    """Test policy metrics computation."""
    rows = [
        {"true_label": 1, "decision": "block", "threshold_used": 0.5},
        {"true_label": 1, "decision": "review", "threshold_used": 0.5},
        {"true_label": 1, "decision": "allow", "threshold_used": 0.5},
        {"true_label": 0, "decision": "allow", "threshold_used": 0.5},
        {"true_label": 0, "decision": "allow", "threshold_used": 0.5},
    ]
    
    metrics = compute_policy_metrics(rows)
    assert metrics["total_transactions"] == 5
    assert metrics["fraud_count"] == 3
    assert metrics["legitimate_count"] == 2
    
    assert metrics["decision_counts"]["block"] == 1
    assert metrics["decision_counts"]["review"] == 1
    assert metrics["decision_counts"]["allow"] == 3
    
    assert metrics["fraud_capture_rate"] == pytest.approx(2.0 / 3.0)
    assert metrics["fraud_miss_rate"] == pytest.approx(1.0 / 3.0)
    assert metrics["legitimate_allow_rate"] == 1.0


def test_simulate_policy_from_scores():
    df = pd.DataFrame({
        "true_label": [1, 0, 0],
        "fraud_probability": [0.9, 0.1, 0.1],
        "rule_risk_score": [0.2, 0.8, 0.1],
        "model_prediction": ["fraud", "legitimate", "legitimate"],
    })
    
    # Block threshold 0.90 -> row 1 blocks (prob 0.9 >= 0.90)
    # Review rule 0.70 -> row 2 reviews (rule 0.8 >= 0.70)
    # row 3 allows
    decisions, metrics = simulate_policy_from_scores(df, 0.70, 0.70, 0.90)
    
    d_list = [d["decision"] for d in decisions]
    assert d_list == ["block", "review", "allow"]


def test_recommend_policy_with_valid():
    """Test recommendation when there's a valid policy."""
    results = [
        {
            "review_rule_risk_threshold": 0.6,
            "review_combined_risk_threshold": 0.6,
            "block_combined_risk_threshold": 0.8,
            "score": 100,
            "metrics": {
                "fraud_capture_rate": 0.99,
                "manual_review_rate": 0.05,
                "legitimate_review_rate": 0.05,
                "block_precision": 0.99,
                "fraud_miss_rate": 0.01,
                "review_precision": 0.5,
            }
        },
        {
            "review_rule_risk_threshold": 0.7,
            "review_combined_risk_threshold": 0.7,
            "block_combined_risk_threshold": 0.8,
            "score": 150,
            "metrics": {
                "fraud_capture_rate": 0.99,
                "manual_review_rate": 0.02, # Better
                "legitimate_review_rate": 0.02,
                "block_precision": 0.99,
                "fraud_miss_rate": 0.01,
                "review_precision": 0.6,
            }
        }
    ]
    
    rec = recommend_policy(results)
    assert rec["meets_constraints"] is True
    assert rec["recommended_thresholds"]["review_rule_risk_threshold"] == 0.7


def test_recommend_policy_all_fail():
    """Test recommendation when all fail constraints, it should pick highest score."""
    results = [
        {
            "review_rule_risk_threshold": 0.6,
            "review_combined_risk_threshold": 0.6,
            "block_combined_risk_threshold": 0.8,
            "score": -500,
            "metrics": {
                "fraud_capture_rate": 0.10, # Fails constraint heavily
                "manual_review_rate": 0.90,
                "legitimate_review_rate": 0.90,
                "block_precision": 0.10,
                "fraud_miss_rate": 0.90,
                "review_precision": 0.10,
            }
        },
        {
            "review_rule_risk_threshold": 0.7,
            "review_combined_risk_threshold": 0.7,
            "block_combined_risk_threshold": 0.8,
            "score": -200,
            "metrics": {
                "fraud_capture_rate": 0.50, # Better but still fails
                "manual_review_rate": 0.50,
                "legitimate_review_rate": 0.50,
                "block_precision": 0.50,
                "fraud_miss_rate": 0.50,
                "review_precision": 0.50,
            }
        }
    ]
    
    rec = recommend_policy(results)
    assert rec["meets_constraints"] is False
    assert rec["recommended_thresholds"]["review_rule_risk_threshold"] == 0.7
    assert len(rec["constraint_failures"]) > 0
