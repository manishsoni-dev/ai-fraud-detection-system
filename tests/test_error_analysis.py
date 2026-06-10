"""Tests for the error_analysis module."""

import json
from pathlib import Path

import pandas as pd
import pytest

from src.error_analysis import (
    analyze_errors,
    save_error_analysis,
    save_error_examples,
)


@pytest.fixture
def sample_policy_df():
    """Return a tiny synthetic DataFrame replicating policy evaluation output."""
    return pd.DataFrame([
        # Missed Fraud
        {
            "true_label": 1,
            "decision": "allow",
            "fraud_probability": 0.1,
            "rule_risk_score": 0.0,
            "is_transfer": True,
            "is_cash_out": False,
            "sender_drained_to_zero": False,
            "nameOrig": "C123",  # Sensitive
        },
        # False Block
        {
            "true_label": 0,
            "decision": "block",
            "fraud_probability": 0.9,
            "rule_risk_score": 0.85,
            "is_transfer": False,
            "is_cash_out": True,
            "sender_drained_to_zero": True,
            "nameDest": "M456",  # Sensitive
        },
        # False Review
        {
            "true_label": 0,
            "decision": "review",
            "fraud_probability": 0.6,
            "rule_risk_score": 0.2,
            "is_transfer": True,
            "is_cash_out": False,
            "sender_drained_to_zero": False,
            "nameOrig": "C789",  # Sensitive
        },
        # Captured Fraud (Block)
        {
            "true_label": 1,
            "decision": "block",
            "fraud_probability": 0.99,
            "rule_risk_score": 0.9,
            "is_transfer": False,
            "is_cash_out": True,
            "sender_drained_to_zero": True,
        },
        # Correct Allow
        {
            "true_label": 0,
            "decision": "allow",
            "fraud_probability": 0.01,
            "rule_risk_score": 0.0,
            "is_transfer": False,
            "is_cash_out": False,
            "sender_drained_to_zero": False,
        },
    ])


@pytest.fixture
def empty_df():
    return pd.DataFrame(columns=[
        "true_label", "decision", "fraud_probability", "rule_risk_score"
    ])


def test_analyze_errors_identifies_counts(sample_policy_df):
    report = analyze_errors(sample_policy_df)
    
    assert report["total_errors"] == 3
    assert report["missed_fraud_count"] == 1
    assert report["false_block_count"] == 1
    assert report["false_review_count"] == 1
    
    # 5 total rows
    assert report["missed_fraud_rate"] == 1 / 5
    assert report["false_block_rate"] == 1 / 5
    assert report["false_review_rate"] == 1 / 5


def test_analyze_errors_computes_summaries(sample_policy_df):
    report = analyze_errors(sample_policy_df)
    
    # False block summary
    fb_sum = report["false_block_summary"]
    assert fb_sum["count"] == 1
    assert fb_sum["average_fraud_probability"] == 0.9
    assert fb_sum["average_rule_risk_score"] == 0.85
    assert fb_sum["common_transaction_types"] == {"CASH_OUT": 1}
    assert fb_sum["common_rule_flags"] == {"sender_drained_to_zero": 1, "is_cash_out": 1}


def test_analyze_errors_handles_empty_dataframe(empty_df):
    report = analyze_errors(empty_df)
    assert report == {}


def test_analyze_errors_handles_missing_flags():
    """Test when rule flag columns are not present."""
    df = pd.DataFrame([
        {
            "true_label": 1,
            "decision": "allow",
            "fraud_probability": 0.5,
            "rule_risk_score": 0.1,
        }
    ])
    report = analyze_errors(df)
    summary = report["missed_fraud_summary"]
    assert summary["common_transaction_types"] == {}
    assert summary["common_rule_flags"] == {}


def test_save_error_examples_drops_sensitive_data(tmp_path, sample_policy_df):
    save_error_examples(sample_policy_df, output_dir=tmp_path)
    
    missed_csv = tmp_path / "missed_frauds.csv"
    assert missed_csv.exists()
    
    df_saved = pd.read_csv(missed_csv)
    assert len(df_saved) == 1
    assert "nameOrig" not in df_saved.columns
    assert "nameDest" not in df_saved.columns
    assert "fraud_probability" in df_saved.columns
