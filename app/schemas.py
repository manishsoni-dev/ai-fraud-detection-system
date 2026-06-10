"""Pydantic schemas for the Fraud Detection REST API.

Defines request and response models used by the FastAPI application.
These schemas are the single source of truth for input validation and
API documentation (OpenAPI / Swagger).

Follows Pydantic v2 conventions throughout.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class TransactionInput(BaseModel):
    """Payload for a single transaction to be scored.

    Required fields
    ---------------
    amount, oldbalanceOrg, newbalanceOrig, oldbalanceDest, newbalanceDest

    Optional fields (default to safe values when omitted)
    ------
    step, type, isFlaggedFraud
    """

    amount: float = Field(..., description="Transaction amount.")
    oldbalanceOrg: float = Field(..., description="Sender balance before transaction.")
    newbalanceOrig: float = Field(..., description="Sender balance after transaction.")
    oldbalanceDest: float = Field(..., description="Recipient balance before transaction.")
    newbalanceDest: float = Field(..., description="Recipient balance after transaction.")
    step: Optional[int] = Field(
        default=0,
        description="Hour step in the simulation (optional).",
    )
    type: Optional[str] = Field(
        default="UNKNOWN",
        description="Transaction type (PAYMENT, TRANSFER, CASH_OUT, DEBIT, CASH_IN).",
    )
    isFlaggedFraud: Optional[int] = Field(
        default=0,
        description="Whether the transaction was already flagged by a rule-based system.",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "amount": 9839.64,
                "oldbalanceOrg": 170136.0,
                "newbalanceOrig": 160296.36,
                "oldbalanceDest": 0.0,
                "newbalanceDest": 0.0,
                "step": 1,
                "type": "PAYMENT",
                "isFlaggedFraud": 0,
            }
        }
    }


class PredictionResponse(BaseModel):
    """Structured fraud prediction result.

    Separates the raw ML model prediction from the final business decision so
    that callers can distinguish low-probability but rule-flagged transactions
    from those that are truly safe to auto-approve.

    Fields
    ------
    model_prediction
        Binary classification based purely on ML probability vs. threshold.
    fraud_probability
        Raw ML fraud probability in [0, 1].
    rule_risk_score
        Rule-based risk score in [0, 1] computed independently of the ML model.
    risk_level
        Combined risk tier derived from max(fraud_probability, rule_risk_score).
    decision
        Final business decision: "allow", "review", or "block".
    threshold_used
        Decision threshold applied to the fraud probability.
    reasons
        Unified human-readable explanation (ML context + rule reasons).
    decision_basis
        Machine-readable list explaining why the specific decision was reached.
    """

    model_prediction: str = Field(
        ...,
        description="ML model classification: 'fraud' or 'legitimate'.",
    )
    fraud_probability: float = Field(
        ...,
        description="Probability that this transaction is fraudulent (0–1).",
    )
    rule_risk_score: float = Field(
        ...,
        description="Deterministic rule-based risk score (0–1).",
    )
    risk_level: str = Field(
        ...,
        description="Combined risk tier: 'low', 'medium', 'high', or 'critical'.",
    )
    decision: str = Field(
        ...,
        description="Final business decision: 'allow', 'review', or 'block'.",
    )
    threshold_used: float = Field(
        ...,
        description="Decision threshold applied to classify the transaction.",
    )
    reasons: List[str] = Field(
        default_factory=list,
        description="Unified explanation (ML context and rule-based signals).",
    )
    decision_basis: List[str] = Field(
        default_factory=list,
        description="Machine-readable reasons behind the final decision.",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "model_prediction": "legitimate",
                "fraud_probability": 0.08,
                "rule_risk_score": 0.65,
                "risk_level": "medium",
                "decision": "review",
                "threshold_used": 0.5,
                "reasons": [
                    "ML model fraud probability (8.0%) is below the decision threshold (0.50).",
                    "Transaction type 'TRANSFER' is commonly associated with fraud.",
                    "Sender account balance was completely drained: amount equals the full opening balance.",
                    "Model probability is below the fraud threshold, but rule-based checks indicate manual review.",
                ],
                "decision_basis": [
                    "Rule-based risk score (0.65) is high (>=0.55) despite a low ML probability.",
                    "Model probability is below the fraud threshold, but rule-based checks indicate manual review.",
                ],
            }
        }
    }


class ThresholdInfoResponse(BaseModel):
    """Response schema for GET /threshold-info."""

    threshold_used_by_prediction: float = Field(
        ...,
        description="The threshold that will be used for /predict when no override is supplied.",
    )
    threshold_source: str = Field(
        ...,
        description="Source of the threshold: 'threshold_summary.json' or 'default_config'.",
    )
    default_threshold: float = Field(
        ...,
        description="The hard-coded default threshold from src.config.",
    )
    threshold_summary_available: bool = Field(
        ...,
        description="Whether reports/threshold_summary.json exists and was loadable.",
    )
