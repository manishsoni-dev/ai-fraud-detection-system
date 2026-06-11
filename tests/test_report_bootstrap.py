import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path

@pytest.fixture
def mock_bootstrap_env(tmp_path, monkeypatch):
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()
    
    mock_model_path = models_dir / "fraud_model.joblib"
    mock_required_files = [
        reports_dir / "policy_evaluation.json",
        reports_dir / "policy_recommendation.json",
        reports_dir / "rule_diagnostics.json",
        reports_dir / "error_analysis.json",
    ]
    
    monkeypatch.setattr("src.report_bootstrap.MODEL_PATH", mock_model_path)
    monkeypatch.setattr("src.report_bootstrap.REPORT_BOOTSTRAP_REQUIRED_FILES", mock_required_files)
    monkeypatch.setattr("src.report_bootstrap.GENERATE_REPORTS_ON_STARTUP", True)
    
    return {
        "model_path": mock_model_path,
        "required_files": mock_required_files,
        "reports_dir": reports_dir,
    }

def test_report_files_status(mock_bootstrap_env):
    from src.report_bootstrap import report_files_status, reports_available
    
    status = report_files_status()
    assert len(status["files"]) == 4
    assert len(status["required_files"]) == 4
    assert len(status["existing_files"]) == 0
    assert len(status["missing_files"]) == 4
    for entry in status["files"]:
        assert entry["exists"] is False
    assert reports_available() is False
    
    mock_bootstrap_env["required_files"][0].touch()
    status = report_files_status()
    assert status["files"][0]["exists"] is True
    assert status["files"][1]["exists"] is False
    assert len(status["existing_files"]) == 1
    assert len(status["missing_files"]) == 3
    assert reports_available() is False
    
    for f in mock_bootstrap_env["required_files"]:
        f.touch()
    status = report_files_status()
    assert len(status["existing_files"]) == 4
    assert status["missing_files"] == []
    assert reports_available() is True

@patch("src.report_bootstrap.generate_reports")
def test_ensure_reports_if_enabled_disabled(mock_gen, mock_bootstrap_env, monkeypatch):
    from src.report_bootstrap import ensure_reports_if_enabled
    monkeypatch.setattr("src.report_bootstrap.GENERATE_REPORTS_ON_STARTUP", False)
    
    res = ensure_reports_if_enabled()
    assert res["bootstrap_enabled"] is False
    assert res["generate_reports_on_startup"] is False
    assert res["reports_available"] is False
    assert len(res["missing_files"]) == 4
    mock_gen.assert_not_called()

@patch("src.report_bootstrap.generate_reports")
def test_ensure_reports_if_enabled_all_exist(mock_gen, mock_bootstrap_env):
    from src.report_bootstrap import ensure_reports_if_enabled
    for f in mock_bootstrap_env["required_files"]:
        f.touch()
        
    res = ensure_reports_if_enabled()
    assert res["bootstrap_enabled"] is True
    assert res["generate_reports_on_startup"] is True
    assert res["reports_available"] is True
    assert res["generated"] == []
    assert res["missing_files"] == []
    mock_gen.assert_not_called()

@patch("src.report_bootstrap.generate_reports")
def test_ensure_reports_if_enabled_model_missing(mock_gen, mock_bootstrap_env):
    from src.report_bootstrap import ensure_reports_if_enabled
    
    res = ensure_reports_if_enabled()
    assert res["bootstrap_enabled"] is True
    assert res["reports_available"] is False
    assert res["skipped_reason"] == "model_artifact_missing"
    assert "model artifact is missing" in res["message"]
    mock_gen.assert_not_called()

@patch("src.report_bootstrap.generate_reports")
def test_ensure_reports_if_enabled_run_bootstrap(mock_gen, mock_bootstrap_env):
    from src.report_bootstrap import ensure_reports_if_enabled
    mock_bootstrap_env["model_path"].touch()
    
    mock_gen.return_value = {
        "success": True,
        "generated": ["policy_evaluation.json", "rule_diagnostics.json"],
        "errors": {},
    }
    
    def side_effect():
        for f in mock_bootstrap_env["required_files"]:
            f.touch()
        return mock_gen.return_value
    mock_gen.side_effect = side_effect
    
    res = ensure_reports_if_enabled()
    assert res["bootstrap_enabled"] is True
    assert res["reports_available"] is True
    assert "policy_evaluation.json" in res["generated"]
    mock_gen.assert_called_once()

@patch("src.rule_diagnostics.DIAGNOSTICS_CSV_PATH", new_callable=MagicMock)
@patch("src.policy_evaluate.evaluate_decision_policy")
@patch("src.policy_evaluate.save_policy_evaluation")
@patch("src.rule_diagnostics.load_policy_evaluation")
@patch("src.rule_diagnostics.summarize_review_drivers")
@patch("src.rule_diagnostics.summarize_false_reviews")
@patch("src.rule_diagnostics.summarize_rule_precision")
@patch("src.rule_diagnostics.save_rule_diagnostics")
@patch("src.policy_calibrate.run_policy_calibration")
@patch("src.error_analysis.load_policy_evaluation")
@patch("src.error_analysis.analyze_errors")
@patch("src.error_analysis.save_error_analysis")
@patch("src.error_analysis.save_error_examples")
@patch("pandas.DataFrame.to_csv")
def test_generate_reports_success(
    mock_to_csv,
    mock_ea_save_examples, mock_ea_save, mock_ea_analyze, mock_ea_load,
    mock_pc_run,
    mock_rd_save, mock_rd_precision, mock_rd_false, mock_rd_drivers, mock_rd_load,
    mock_pe_save, mock_pe_evaluate,
    mock_diag_csv,
    mock_bootstrap_env
):
    from src.report_bootstrap import generate_reports
    
    mock_rd_drivers.return_value = {"driver": 1}
    mock_rd_false.return_value = {"false": 2}
    mock_rd_precision.return_value = {"rule_flag_precision": {"rule1": {"precision": 3}}}
    
    res = generate_reports()
    
    assert res["success"] is True
    assert "policy_evaluation.json" in res["generated"]
    assert "rule_diagnostics.json" in res["generated"]
    assert "policy_recommendation.json" in res["generated"]
    assert "error_analysis.json" in res["generated"]
    assert len(res["errors"]) == 0

@patch("src.policy_evaluate.evaluate_decision_policy")
def test_generate_reports_first_fails_aborts(mock_pe_evaluate, mock_bootstrap_env):
    from src.report_bootstrap import generate_reports
    mock_pe_evaluate.side_effect = Exception("Pe evaluate failed")
    
    res = generate_reports()
    assert res["success"] is False
    assert len(res["generated"]) == 0
    assert "policy_evaluation" in res["errors"]

@patch("src.report_bootstrap.MODEL_PATH")
@patch("src.report_bootstrap.reports_available")
@patch("src.report_bootstrap.generate_reports")
def test_main_cli(mock_gen, mock_avail, mock_model_path, monkeypatch):
    from src.report_bootstrap import main
    
    mock_model_path.exists.return_value = False
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
    
    mock_model_path.exists.return_value = True
    mock_avail.return_value = True
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 0
    
    mock_avail.return_value = False
    mock_gen.return_value = {"success": True, "generated": ["report.json"], "errors": {}}
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 0
    
    mock_gen.return_value = {"success": False, "generated": [], "errors": {"error": "msg"}}
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
