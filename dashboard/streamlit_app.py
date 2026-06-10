"""Premium Streamlit Dashboard for AI Fraud Detection Risk Engine."""

import json
from pathlib import Path
import sys
from typing import Any, Dict
import base64

import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.predict import predict_transaction

# --- Layout config ---
st.set_page_config(
    page_title="AI Fraud Risk Engine",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS Injection ---
st.markdown("""
<style>
    /* Global Background and Fonts */
    .stApp {
        background-color: #0d1117;
        color: #c9d1d9;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    
    /* Hero Section */
    .hero-container {
        padding: 2.5rem 2rem;
        background: linear-gradient(135deg, rgba(22, 27, 34, 0.8) 0%, rgba(13, 17, 23, 0.9) 100%);
        border: 1px solid rgba(48, 54, 61, 0.8);
        border-radius: 16px;
        margin-bottom: 2.5rem;
        box-shadow: 0 8px 24px rgba(0,0,0,0.2);
        backdrop-filter: blur(10px);
        animation: borderPulse 4s infinite alternate;
    }
    @keyframes borderPulse {
        0% { border-color: rgba(48, 54, 61, 0.8); }
        100% { border-color: rgba(88, 166, 255, 0.3); }
    }
    .hero-text h1 {
        font-size: 2.8rem;
        font-weight: 800;
        letter-spacing: -0.5px;
        color: #ffffff;
        margin-bottom: 0.5rem;
    }
    .hero-text p {
        font-size: 1.1rem;
        color: #8b949e;
        margin-bottom: 1.5rem;
    }
    .badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 6px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-right: 0.75rem;
        margin-bottom: 0.5rem;
        border: 1px solid;
    }
    .badge-active { 
        background: rgba(46, 160, 67, 0.1); 
        border-color: rgba(46, 160, 67, 0.4); 
        color: #3fb950; 
    }
    .badge-inactive { 
        background: rgba(139, 148, 158, 0.1); 
        border-color: rgba(139, 148, 158, 0.2); 
        color: #8b949e; 
    }
    
    /* KPI Cards */
    .kpi-container {
        display: flex;
        flex-direction: column;
        background: rgba(22, 27, 34, 0.6);
        border: 1px solid rgba(48, 54, 61, 0.5);
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
        height: 100%;
        backdrop-filter: blur(8px);
        animation: fadeIn 0.5s ease-out;
    }
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .kpi-container:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 20px rgba(0,0,0,0.2);
        border-color: rgba(139, 148, 158, 0.5);
    }
    .kpi-title {
        font-size: 0.85rem;
        color: #8b949e;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 0.75rem;
    }
    .kpi-value {
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0.25rem;
    }
    .kpi-subtext {
        font-size: 0.85rem;
        font-weight: 500;
        padding: 0.2rem 0.5rem;
        border-radius: 4px;
        display: inline-block;
    }
    
    /* KPI Tones */
    .tone-neutral .kpi-value { color: #ffffff; }
    .tone-neutral .kpi-subtext { color: #8b949e; background: rgba(139, 148, 158, 0.1); }
    
    .tone-good .kpi-value { color: #3fb950; }
    .tone-good .kpi-subtext { color: #3fb950; background: rgba(46, 160, 67, 0.1); }
    
    .tone-warning .kpi-value { color: #d29922; }
    .tone-warning .kpi-subtext { color: #d29922; background: rgba(210, 153, 34, 0.1); }
    
    .tone-critical .kpi-value { color: #f85149; }
    .tone-critical .kpi-subtext { color: #f85149; background: rgba(248, 81, 73, 0.1); }
    
    /* Prediction Result Cards */
    .decision-card {
        padding: 2rem;
        border-radius: 16px;
        margin-top: 1.5rem;
        margin-bottom: 1.5rem;
        border: 2px solid;
        text-align: center;
        box-shadow: 0 8px 24px rgba(0,0,0,0.2);
    }
    .decision-allow { 
        background: linear-gradient(180deg, rgba(46, 160, 67, 0.05) 0%, rgba(46, 160, 67, 0.15) 100%); 
        border-color: rgba(46, 160, 67, 0.4); 
    }
    .decision-allow h2 { color: #3fb950; font-size: 2.5rem; margin-bottom: 0.5rem; }
    
    .decision-review { 
        background: linear-gradient(180deg, rgba(210, 153, 34, 0.05) 0%, rgba(210, 153, 34, 0.15) 100%); 
        border-color: rgba(210, 153, 34, 0.4); 
    }
    .decision-review h2 { color: #d29922; font-size: 2.5rem; margin-bottom: 0.5rem; }
    
    .decision-block { 
        background: linear-gradient(180deg, rgba(248, 81, 73, 0.05) 0%, rgba(248, 81, 73, 0.15) 100%); 
        border-color: rgba(248, 81, 73, 0.4); 
    }
    .decision-block h2 { color: #f85149; font-size: 2.5rem; margin-bottom: 0.5rem; }
</style>
""", unsafe_allow_html=True)


REPORTS_DIR = ROOT_DIR / "reports"
POLICY_EVAL_JSON = REPORTS_DIR / "policy_evaluation.json"
RULE_DIAGNOSTICS_JSON = REPORTS_DIR / "rule_diagnostics.json"
POLICY_REC_JSON = REPORTS_DIR / "policy_recommendation.json"
ERROR_ANALYSIS_JSON = REPORTS_DIR / "error_analysis.json"

MISSED_FRAUDS_CSV = REPORTS_DIR / "missed_frauds.csv"
FALSE_BLOCKS_CSV = REPORTS_DIR / "false_blocks.csv"


# --- Helpers ---

def load_json_report(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def load_csv_report(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)

def format_percent(value: Any) -> str:
    try:
        return f"{float(value):.2%}"
    except (ValueError, TypeError):
        return "0.00%"

def format_number(value: Any) -> str:
    try:
        return f"{int(value):,}"
    except (ValueError, TypeError):
        return "0"

def get_metric_tone(metric_name: str, value: float) -> str:
    """Returns tone: neutral, good, warning, critical"""
    try:
        val = float(value)
    except (ValueError, TypeError):
        return "neutral"
        
    if metric_name == "fraud_capture_rate":
        return "good" if val >= 0.98 else "warning" if val >= 0.95 else "critical"
    elif metric_name == "fraud_miss_rate":
        return "good" if val <= 0.01 else "warning" if val <= 0.05 else "critical"
    elif metric_name == "manual_review_rate":
        return "good" if val <= 0.05 else "warning" if val <= 0.15 else "critical"
    elif metric_name == "block_precision":
        return "good" if val >= 0.95 else "warning" if val >= 0.80 else "critical"
    elif metric_name == "review_precision":
        return "good" if val >= 0.20 else "warning" if val >= 0.05 else "neutral"
    return "neutral"

def render_kpi_card(title: str, value: str, subtitle: str = None, tone: str = "neutral"):
    sub_html = f'<div class="kpi-subtext">{subtitle}</div>' if subtitle else ""
    html = f"""
    <div class="kpi-container tone-{tone}">
        <div class="kpi-title">{title}</div>
        <div class="kpi-value">{value}</div>
        {sub_html}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def render_status_badge(label: str, active: bool) -> str:
    css_class = "badge-active" if active else "badge-inactive"
    icon = "●" if active else "○"
    return f'<span class="badge {css_class}">{icon} {label}</span>'

def render_decision_card(decision: str, risk_level: str, model_prob: float, rule_score: float):
    dec = decision.lower()
    css_class = f"decision-{dec}" if dec in ["allow", "review", "block"] else "decision-allow"
    
    html = f"""
    <div class="decision-card {css_class}">
        <h2>{decision.upper()}</h2>
        <p>Risk Level: <strong>{risk_level.upper()}</strong></p>
        <div style="display:flex; justify-content:center; gap: 2rem; margin-top: 1rem;">
            <div>
                <div style="font-size:0.8rem; color:#8b949e;">Model Prob</div>
                <div style="font-size:1.2rem; font-weight:bold;">{model_prob:.4f}</div>
            </div>
            <div>
                <div style="font-size:0.8rem; color:#8b949e;">Rule Score</div>
                <div style="font-size:1.2rem; font-weight:bold;">{rule_score:.4f}</div>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


# --- Main Application ---
def main():
    # Load data
    policy_metrics = load_json_report(POLICY_EVAL_JSON)
    rule_diagnostics = load_json_report(RULE_DIAGNOSTICS_JSON)
    policy_rec = load_json_report(POLICY_REC_JSON)
    error_analysis = load_json_report(ERROR_ANALYSIS_JSON)

    # --- Sidebar Navigation ---
    with st.sidebar:
        st.markdown("<h2 style='color:#58a6ff;'>Risk Command Center</h2>", unsafe_allow_html=True)
        page = st.radio("Navigation", [
            "Executive Overview",
            "Decision Breakdown",
            "Policy Calibration",
            "Rule Diagnostics",
            "Error Analysis",
            "Live Risk Simulator",
        ])
        st.markdown("---")
        st.caption("AI Fraud Detection System v2.0")

    # --- Hero Section ---
    badges_html = ""
    badges_html += render_status_badge("Model Loaded", True)
    badges_html += render_status_badge("Policy Calibrated", bool(policy_metrics))
    badges_html += render_status_badge("Rule Diagnostics Available", bool(rule_diagnostics))
    badges_html += render_status_badge("Error Analysis Available", bool(error_analysis))

    hero_html = f"""
    <div class="hero-container">
        <div class="hero-text">
            <h1>Fraud Risk Engine</h1>
            <p>ML-powered transaction fraud detection with calibrated decision policy and rule diagnostics.</p>
            <div>
                {badges_html}
            </div>
        </div>
    </div>
    """
    st.markdown(hero_html, unsafe_allow_html=True)

    if not policy_metrics and page != "Live Risk Simulator":
        st.warning("Reports are missing. Please run `python -m src.policy_evaluate` first.")
        return

    # ---------------------------------------------------------
    # A. Executive Overview
    # ---------------------------------------------------------
    if page == "Executive Overview":
        st.markdown("### Executive Dashboard")
        
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            val = policy_metrics.get('fraud_capture_rate', 0)
            sub = "Excellent" if val >= 0.98 else "Needs improvement"
            render_kpi_card("Fraud Capture Rate", format_percent(val), sub, get_metric_tone("fraud_capture_rate", val))
        with c2:
            val = policy_metrics.get('manual_review_rate', 0)
            sub = "Low workload" if val <= 0.01 else "High workload"
            render_kpi_card("Manual Review Rate", format_percent(val), sub, get_metric_tone("manual_review_rate", val))
        with c3:
            val = policy_metrics.get('block_precision', 0)
            sub = "Strong" if val >= 0.95 else "Review threshold"
            render_kpi_card("Block Precision", format_percent(val), sub, get_metric_tone("block_precision", val))
        with c4:
            val = policy_metrics.get('fraud_miss_rate', 0)
            sub = "Watch" if val > 0.01 else "Safe"
            render_kpi_card("Fraud Miss Rate", format_percent(val), sub, get_metric_tone("fraud_miss_rate", val))
            
        st.markdown("<br>", unsafe_allow_html=True)
        
        c5, c6, c7, c8 = st.columns(4)
        with c5:
            render_kpi_card("Total Transactions", format_number(policy_metrics.get('total_transactions', 0)), "Analyzed volume", "neutral")
        with c6:
            render_kpi_card("Fraud Count", format_number(policy_metrics.get('fraud_count', 0)), "Detected anomalies", "neutral")
        with c7:
            val = policy_metrics.get('legitimate_review_rate', 0)
            render_kpi_card("Legit Review Rate", format_percent(val), "Customer friction", get_metric_tone("manual_review_rate", val))
        with c8:
            val = policy_metrics.get('review_precision', 0)
            render_kpi_card("Review Precision", format_percent(val), "Hit rate in queue", get_metric_tone("review_precision", val))

        st.markdown("<br>### Policy Performance Summary", unsafe_allow_html=True)
        
        summary_data = {
            "Metric": ["Fraud Capture", "Review Precision", "Block Precision", "Manual Review", "Fraud Miss"],
            "Rate": [
                policy_metrics.get('fraud_capture_rate', 0),
                policy_metrics.get('review_precision', 0),
                policy_metrics.get('block_precision', 0),
                policy_metrics.get('manual_review_rate', 0),
                policy_metrics.get('fraud_miss_rate', 0)
            ]
        }
        df_summary = pd.DataFrame(summary_data)
        st.bar_chart(df_summary.set_index("Metric"))

    # ---------------------------------------------------------
    # B. Decision Breakdown
    # ---------------------------------------------------------
    elif page == "Decision Breakdown":
        st.markdown("### Decision Distribution")
        
        counts = policy_metrics.get("decision_counts", {})
        if not counts:
            st.info("No decision counts available.")
            return
            
        c1, c2, c3 = st.columns(3)
        with c1: render_kpi_card("Allowed", format_number(counts.get('allow', 0)), "Automated clearance", "good")
        with c2: render_kpi_card("Reviewed", format_number(counts.get('review', 0)), "Manual queue", "warning")
        with c3: render_kpi_card("Blocked", format_number(counts.get('block', 0)), "Hard stops", "critical")
        
        st.markdown("<br>#### Outcome by True Label", unsafe_allow_html=True)

        crosstab = policy_metrics.get("decision_crosstab", {})
        if crosstab:
            df_cross = pd.DataFrame.from_dict(crosstab, orient="index")
            cols = [c for c in ["allow", "review", "block"] if c in df_cross.columns]
            df_cross = df_cross[cols]
            
            chart_df = df_cross.T
            chart_df.columns = ["Legitimate", "Fraud"] if list(chart_df.columns) == [0, 1] else chart_df.columns
            st.bar_chart(chart_df, color=["#3fb950", "#f85149"])
            
            st.markdown("#### Raw Tabular Matrix")
            st.dataframe(df_cross, use_container_width=True)

    # ---------------------------------------------------------
    # C. Policy Calibration
    # ---------------------------------------------------------
    elif page == "Policy Calibration":
        st.markdown("### Policy Calibration Recommendations")
        if not policy_rec:
            st.warning("Run `python -m src.policy_calibrate` to generate recommendations.")
            return
            
        c1, c2 = st.columns([1, 2])
        
        with c1:
            st.markdown("#### Recommended Thresholds")
            rec = policy_rec.get("recommended_thresholds", {})
            st.json(rec)
            
            meets_constraints = policy_rec.get("meets_constraints", False)
            if meets_constraints:
                st.success("Optimal Policy Found")
            else:
                st.error("Constraints Not Met")
                for f in policy_rec.get("constraint_failures", []):
                    st.caption(f"- {f}")
        
        with c2:
            st.markdown("#### Pareto Frontier Options")
            pareto = policy_rec.get("pareto_options", {})
            if pareto:
                for opt_name, metrics in pareto.items():
                    with st.expander(f"Option: {opt_name.replace('_', ' ').title()}"):
                        c_a, c_b, c_c = st.columns(3)
                        c_a.metric("Review Rate", format_percent(metrics.get("manual_review_rate", 0)))
                        c_b.metric("Capture Rate", format_percent(metrics.get("fraud_capture_rate", 0)))
                        c_c.metric("Review Precision", format_percent(metrics.get("review_precision", 0)))
                        st.json(metrics)

    # ---------------------------------------------------------
    # D. Rule Diagnostics
    # ---------------------------------------------------------
    elif page == "Rule Diagnostics":
        st.markdown("### Engine Diagnostics")
        if not rule_diagnostics:
            st.warning("Run `python -m src.rule_diagnostics` to generate diagnostics.")
            return

        c1, c2 = st.columns([1, 1])
        with c1:
            st.markdown("#### False Review Drivers")
            top_drivers = rule_diagnostics.get("top_false_review_rule_flags", {})
            if top_drivers:
                df_drivers = pd.DataFrame(list(top_drivers.items()), columns=["Rule Flag", "False Reviews"])
                st.dataframe(df_drivers, use_container_width=True, hide_index=True)
            
        with c2:
            st.markdown("#### Rule Flag Precision")
            flag_prec = rule_diagnostics.get("rule_flag_precision", {})
            if flag_prec:
                df_prec = pd.DataFrame.from_dict(flag_prec, orient="index")
                if "precision" in df_prec.columns:
                    df_prec["precision"] = df_prec["precision"].apply(lambda x: f"{x:.2%}")
                st.dataframe(df_prec, use_container_width=True)

    # ---------------------------------------------------------
    # E. Error Analysis
    # ---------------------------------------------------------
    elif page == "Error Analysis":
        st.markdown("### Error Post-Mortem")
        if not error_analysis:
            st.warning("Run `python -m src.error_analysis` to generate error analysis.")
            return

        c1, c2, c3, c4 = st.columns(4)
        with c1: render_kpi_card("Total Errors", format_number(error_analysis.get("total_errors", 0)))
        with c2: render_kpi_card("Missed Frauds", format_number(error_analysis.get("missed_fraud_count", 0)), tone="critical" if error_analysis.get("missed_fraud_count", 0) > 0 else "good")
        with c3: render_kpi_card("False Blocks", format_number(error_analysis.get("false_block_count", 0)), tone="warning")
        with c4: render_kpi_card("False Reviews", format_number(error_analysis.get("false_review_count", 0)), tone="warning")

        st.markdown("<br>", unsafe_allow_html=True)
        
        tab1, tab2, tab3 = st.tabs(["Missed Frauds", "False Blocks", "False Reviews"])
        with tab1:
            st.json(error_analysis.get("missed_fraud_summary", {}))
            missed_df = load_csv_report(MISSED_FRAUDS_CSV)
            if not missed_df.empty:
                st.dataframe(missed_df.head(25), use_container_width=True)
                
        with tab2:
            st.json(error_analysis.get("false_block_summary", {}))
            false_block_df = load_csv_report(FALSE_BLOCKS_CSV)
            if not false_block_df.empty:
                st.dataframe(false_block_df.head(25), use_container_width=True)
                
        with tab3:
            st.json(error_analysis.get("false_review_summary", {}))

    # ---------------------------------------------------------
    # F. Live Risk Simulator
    # ---------------------------------------------------------
    elif page == "Live Risk Simulator":
        st.markdown("### Interactive Risk Simulator")
        
        demo_presets = {
            "Custom": {},
            "Suspicious transfer drain": {"amount": 250000.0, "type": "TRANSFER", "oldbalanceOrg": 250000.0, "newbalanceOrig": 0.0, "oldbalanceDest": 0.0, "newbalanceDest": 250000.0, "isFlaggedFraud": 1},
            "Legitimate payment": {"amount": 150.0, "type": "PAYMENT", "oldbalanceOrg": 5000.0, "newbalanceOrig": 4850.0, "oldbalanceDest": 1000.0, "newbalanceDest": 1150.0, "isFlaggedFraud": 0},
            "High-value cash-out": {"amount": 800000.0, "type": "CASH_OUT", "oldbalanceOrg": 850000.0, "newbalanceOrig": 50000.0, "oldbalanceDest": 120000.0, "newbalanceDest": 920000.0, "isFlaggedFraud": 0},
            "Source-flagged fraud": {"amount": 10000.0, "type": "TRANSFER", "oldbalanceOrg": 10000.0, "newbalanceOrig": 0.0, "oldbalanceDest": 0.0, "newbalanceDest": 0.0, "isFlaggedFraud": 1},
        }
        
        demo_choice = st.selectbox("Load demo transaction", list(demo_presets.keys()))
        preset = demo_presets[demo_choice]

        with st.form("prediction_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                tx_type = st.selectbox("Type", ["TRANSFER", "CASH_OUT", "PAYMENT", "DEBIT", "CASH_IN"], index=["TRANSFER", "CASH_OUT", "PAYMENT", "DEBIT", "CASH_IN"].index(preset.get("type", "TRANSFER")))
                amount = st.number_input("Amount", value=preset.get("amount", 125000.0), step=1000.0)
                step = st.number_input("Step", value=preset.get("step", 10), min_value=1)
            with c2:
                oldbalanceOrg = st.number_input("Sender Old Bal", value=preset.get("oldbalanceOrg", 125000.0))
                newbalanceOrig = st.number_input("Sender New Bal", value=preset.get("newbalanceOrig", 0.0))
                is_flagged = st.selectbox("IsFlaggedFraud?", [0, 1], index=preset.get("isFlaggedFraud", 0))
            with c3:
                oldbalanceDest = st.number_input("Dest Old Bal", value=preset.get("oldbalanceDest", 0.0))
                newbalanceDest = st.number_input("Dest New Bal", value=preset.get("newbalanceDest", 125000.0))
                st.markdown("<br>", unsafe_allow_html=True)
                submitted = st.form_submit_button("Launch Inference 🚀", use_container_width=True)
            
        if submitted:
            payload = {
                "amount": amount,
                "oldbalanceOrg": oldbalanceOrg,
                "newbalanceOrig": newbalanceOrig,
                "oldbalanceDest": oldbalanceDest,
                "newbalanceDest": newbalanceDest,
                "step": step,
                "type": tx_type,
                "isFlaggedFraud": is_flagged,
            }
            
            with st.spinner("Processing..."):
                try:
                    result = predict_transaction(payload)
                    
                    decision = result.get('decision', 'N/A')
                    risk_level = result.get('risk_level', 'N/A')
                    model_prob = result.get('fraud_probability', 0)
                    rule_score = result.get('rule_risk_score', 0)
                    
                    render_decision_card(decision, risk_level, model_prob, rule_score)
                    
                    st.markdown("#### Decision Reasons")
                    for r in result.get("reasons", []):
                        st.info(r)
                        
                    with st.expander("Diagnostic Rule Flags Extracted"):
                        st.json(result.get("rule_flags", {}))
                except Exception as e:
                    st.error(f"Prediction failed: {e}")

if __name__ == "__main__":
    main()
