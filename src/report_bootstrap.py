"""Report bootstrap for production / demo deployments.

This module is responsible for ensuring the four analytical JSON reports
that the API report-endpoints serve are present before the server starts.

Reports generated (in dependency order):
1. policy_evaluation.json   — via src.policy_evaluate
2. rule_diagnostics.json    — via src.rule_diagnostics  (needs policy_evaluation.csv)
3. policy_recommendation.json — via src.policy_calibrate (needs policy_evaluation.csv)
4. error_analysis.json      — via src.error_analysis    (needs policy_evaluation.csv)

Design constraints:
- Uses direct Python function calls, NOT subprocess / shell commands.
- Never raises on missing model; returns a structured status dict instead.
- Safe to import even when the model artifact is absent (lazy imports inside functions).
- Default: GENERATE_REPORTS_ON_STARTUP=false → instant local dev startup.

CLI usage (for manual bootstrap):
    python -m src.report_bootstrap

Environment variables:
    GENERATE_REPORTS_ON_STARTUP  — "true" to auto-generate on startup (default: false)
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from .config import (
    MODEL_PATH,
    REPORT_BOOTSTRAP_REQUIRED_FILES,
    GENERATE_REPORTS_ON_STARTUP,
)

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def _report_file_entries() -> List[Dict[str, Any]]:
    """Return per-file status entries for each required report."""
    return [
        {
            "name": path.name,
            "path": str(path),
            "exists": path.exists(),
        }
        for path in REPORT_BOOTSTRAP_REQUIRED_FILES
    ]


def report_files_status() -> Dict[str, Any]:
    """Return required, existing, and missing report file status.

    Returns
    -------
    dict with keys:
    ``required_files``, ``existing_files``, ``missing_files``, and ``files``.
    """
    entries = _report_file_entries()
    return {
        "required_files": [entry["path"] for entry in entries],
        "existing_files": [entry["path"] for entry in entries if entry["exists"]],
        "missing_files": [entry["path"] for entry in entries if not entry["exists"]],
        "files": entries,
    }


def reports_available() -> bool:
    """Return True if every required report file exists on disk."""
    return len(report_files_status()["missing_files"]) == 0


def _status_message(
    reports_are_available: bool,
    *,
    enabled: bool,
    skipped_reason: str | None = None,
    errors: Dict[str, str] | None = None,
) -> str:
    """Build a concise human-readable status message."""
    if reports_are_available:
        return "All required analytical reports are available."
    if skipped_reason == "model_artifact_missing":
        return (
            "Report generation is enabled, but the model artifact is missing; "
            "the API is running in degraded mode."
        )
    if errors:
        return "Report generation finished with errors; some reports are missing."
    if enabled:
        return "Report generation is enabled, but some reports are missing."
    return "Report generation is disabled; some reports are missing."


def _base_status(*, enabled: bool) -> Dict[str, Any]:
    """Return the public report status shape plus compatibility fields."""
    file_status = report_files_status()
    available = len(file_status["missing_files"]) == 0
    return {
        **file_status,
        "reports_available": available,
        "generate_reports_on_startup": enabled,
        "bootstrap_enabled": enabled,
        "message": _status_message(available, enabled=enabled),
    }


def generate_reports() -> Dict[str, Any]:
    """Generate all four analytical reports in dependency order.

    Calls each analytical module's public functions directly (no subprocess).
    Requires the model artifact to be present at MODEL_PATH.

    Returns
    -------
    dict
        ``{"success": bool, "generated": [str, ...], "errors": {name: str, ...}}``
    """
    generated: List[str] = []
    errors: Dict[str, str] = {}

    # --- 1. Policy evaluation (generates policy_evaluation.json + .csv) -----
    try:
        log.info("Bootstrap: running policy evaluation…")
        from .policy_evaluate import evaluate_decision_policy, save_policy_evaluation
        report = evaluate_decision_policy()
        save_policy_evaluation(report)
        generated.append("policy_evaluation.json")
        log.info("Bootstrap: ✓ policy_evaluation.json")
    except Exception as exc:  # noqa: BLE001
        errors["policy_evaluation"] = str(exc)
        log.error("Bootstrap: ✗ policy_evaluation failed: %s", exc)
        # Downstream reports all need policy_evaluation.csv — abort early.
        return {"success": False, "generated": generated, "errors": errors}

    # --- 2. Rule diagnostics (needs policy_evaluation.csv) -------------------
    try:
        log.info("Bootstrap: running rule diagnostics…")
        from .rule_diagnostics import (
            load_policy_evaluation,
            summarize_review_drivers,
            summarize_false_reviews,
            summarize_rule_precision,
            save_rule_diagnostics,
            DIAGNOSTICS_CSV_PATH,
        )
        import pandas as pd

        df = load_policy_evaluation()
        diag_report: Dict[str, Any] = {}
        diag_report.update(summarize_review_drivers(df))
        diag_report.update(summarize_false_reviews(df))
        diag_report.update(summarize_rule_precision(df))
        save_rule_diagnostics(diag_report)

        # Also save the CSV side-product
        flag_precision_df = pd.DataFrame.from_dict(
            diag_report["rule_flag_precision"], orient="index"
        )
        flag_precision_df.index.name = "rule_flag"
        flag_precision_df.reset_index(inplace=True)
        flag_precision_df.to_csv(DIAGNOSTICS_CSV_PATH, index=False)

        generated.append("rule_diagnostics.json")
        log.info("Bootstrap: ✓ rule_diagnostics.json")
    except Exception as exc:  # noqa: BLE001
        errors["rule_diagnostics"] = str(exc)
        log.error("Bootstrap: ✗ rule_diagnostics failed: %s", exc)

    # --- 3. Policy calibration (needs policy_evaluation.csv) -----------------
    try:
        log.info("Bootstrap: running policy calibration…")
        from .policy_calibrate import run_policy_calibration
        run_policy_calibration()
        generated.append("policy_recommendation.json")
        log.info("Bootstrap: ✓ policy_recommendation.json")
    except Exception as exc:  # noqa: BLE001
        errors["policy_calibration"] = str(exc)
        log.error("Bootstrap: ✗ policy_calibration failed: %s", exc)

    # --- 4. Error analysis (needs policy_evaluation.csv) ---------------------
    try:
        log.info("Bootstrap: running error analysis…")
        from .error_analysis import (
            load_policy_evaluation as load_ea_df,
            analyze_errors,
            save_error_analysis,
            save_error_examples,
        )
        ea_df = load_ea_df()
        ea_report = analyze_errors(ea_df)
        save_error_analysis(ea_report)
        save_error_examples(ea_df)
        generated.append("error_analysis.json")
        log.info("Bootstrap: ✓ error_analysis.json")
    except Exception as exc:  # noqa: BLE001
        errors["error_analysis"] = str(exc)
        log.error("Bootstrap: ✗ error_analysis failed: %s", exc)

    return {
        "success": len(errors) == 0,
        "generated": generated,
        "errors": errors,
    }


def ensure_reports_if_enabled() -> Dict[str, Any]:
    """Conditionally generate reports based on env config.

    Called from the production startup script. Returns a status dict
    suitable for logging or the ``/report-status`` endpoint.

    Logic
    -----
    - If ``GENERATE_REPORTS_ON_STARTUP`` is false → skip, return status.
    - If all report files already exist → skip (idempotent).
    - If model artifact is absent → skip with a warning (degraded mode).
    - Otherwise → call ``generate_reports()``.
    """
    status_info = _base_status(enabled=GENERATE_REPORTS_ON_STARTUP)

    if not GENERATE_REPORTS_ON_STARTUP:
        log.info(
            "Bootstrap: GENERATE_REPORTS_ON_STARTUP=false — skipping report generation."
        )
        return status_info

    if status_info["reports_available"]:
        log.info("Bootstrap: all reports already present — skipping generation.")
        return {**status_info, "generated": [], "errors": {}}

    if not MODEL_PATH.exists():
        log.warning(
            "Bootstrap: GENERATE_REPORTS_ON_STARTUP=true but model artifact missing "
            "at %s. Cannot generate reports. Continuing in degraded mode.",
            MODEL_PATH,
        )
        status_info.update(
            {
                "skipped_reason": "model_artifact_missing",
                "message": _status_message(
                    False,
                    enabled=True,
                    skipped_reason="model_artifact_missing",
                ),
            }
        )
        return status_info

    log.info("Bootstrap: generating missing reports…")
    result = generate_reports()

    updated_status = _base_status(enabled=True)
    updated_status.update(result)
    updated_status["message"] = _status_message(
        updated_status["reports_available"],
        enabled=True,
        errors=result.get("errors"),
    )
    return updated_status


# ---------------------------------------------------------------------------
# CLI entry-point (python -m src.report_bootstrap)
# ---------------------------------------------------------------------------


def main() -> None:
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    print("=" * 60)
    print("  AI Fraud Detection — Report Bootstrap")
    print("=" * 60)

    if not MODEL_PATH.exists():
        print(f"\n⚠  Model artifact not found at: {MODEL_PATH}")
        print("   Run './scripts/train.sh' first, then re-run this command.")
        sys.exit(1)

    if reports_available():
        print("\n✓ All required reports already present — nothing to do.\n")
        for entry in report_files_status()["files"]:
            print(f"  ✓ {entry['name']}")
        sys.exit(0)

    print("\nGenerating missing reports…\n")
    result = generate_reports()

    print("\nResults:")
    for name in result["generated"]:
        print(f"  ✓ {name}")
    for name, err in result["errors"].items():
        print(f"  ✗ {name}: {err}")

    if result["success"]:
        print("\n✓ All reports generated successfully.")
        sys.exit(0)
    else:
        print("\n✗ Some reports failed to generate (see above).")
        sys.exit(1)


if __name__ == "__main__":
    main()
