"""Tests for dashboard helper functions."""

import json
from pathlib import Path

import pandas as pd
import pytest

from dashboard.streamlit_app import (
    format_percent,
    format_number,
    get_metric_tone,
    render_status_badge,
    load_csv_report,
    load_json_report,
)


def test_format_percent():
    assert format_percent(0.1234) == "12.34%"
    assert format_percent("0.5") == "50.00%"
    assert format_percent("invalid") == "0.00%"
    assert format_percent(None) == "0.00%"

def test_format_number():
    assert format_number(12345) == "12,345"
    assert format_number(1234.5) == "1,234"
    assert format_number("999") == "999"
    assert format_number("invalid") == "0"
    assert format_number(None) == "0"

def test_get_metric_tone():
    # fraud_capture_rate
    assert get_metric_tone("fraud_capture_rate", 0.99) == "good"
    assert get_metric_tone("fraud_capture_rate", 0.96) == "warning"
    assert get_metric_tone("fraud_capture_rate", 0.90) == "critical"
    
    # manual_review_rate
    assert get_metric_tone("manual_review_rate", 0.04) == "good"
    assert get_metric_tone("manual_review_rate", 0.10) == "warning"
    assert get_metric_tone("manual_review_rate", 0.20) == "critical"
    
    # fallback
    assert get_metric_tone("unknown", 100) == "neutral"
    assert get_metric_tone("fraud_capture_rate", "invalid") == "neutral"

def test_render_status_badge():
    active_html = render_status_badge("Test", True)
    assert "badge-active" in active_html
    assert "Test" in active_html
    assert "●" in active_html
    
    inactive_html = render_status_badge("Test2", False)
    assert "badge-inactive" in inactive_html
    assert "○" in inactive_html

def test_load_json_report_existing(tmp_path):
    json_path = tmp_path / "test.json"
    data = {"key": "value"}
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f)
        
    result = load_json_report(json_path)
    assert result == {"key": "value"}

def test_load_json_report_missing(tmp_path):
    json_path = tmp_path / "missing.json"
    result = load_json_report(json_path)
    assert result == {}

def test_load_csv_report_existing(tmp_path):
    csv_path = tmp_path / "test.csv"
    df = pd.DataFrame({"col1": [1, 2]})
    df.to_csv(csv_path, index=False)
    
    result = load_csv_report(csv_path)
    assert not result.empty
    assert list(result["col1"]) == [1, 2]

def test_load_csv_report_missing(tmp_path):
    csv_path = tmp_path / "missing.csv"
    result = load_csv_report(csv_path)
    assert result.empty
    assert isinstance(result, pd.DataFrame)
