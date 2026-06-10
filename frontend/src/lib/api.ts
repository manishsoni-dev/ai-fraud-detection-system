export interface TransactionInput {
  amount: number;
  oldbalanceOrg: number;
  newbalanceOrig: number;
  oldbalanceDest: number;
  newbalanceDest: number;
  step: number;
  type: string;
  isFlaggedFraud: number;
}

export interface PredictionResponse {
  model_prediction: 'fraud' | 'legitimate';
  fraud_probability: number;
  rule_risk_score: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  decision: 'allow' | 'review' | 'block';
  threshold_used: number;
  reasons: string[];
  decision_basis: string[];
}

export interface DecisionCounts {
  allow: number;
  review: number;
  block: number;
}

export interface TrueLabelBreakdown {
  allow: number;
  review: number;
  block: number;
}

export interface DecisionByTrueLabel {
  fraud: TrueLabelBreakdown;
  legitimate: TrueLabelBreakdown;
}

export interface PolicyMetrics {
  total_transactions: number;
  fraud_count: number;
  legitimate_count: number;
  decision_counts: DecisionCounts;
  decision_by_true_label: DecisionByTrueLabel;
  fraud_capture_rate: number;
  fraud_block_rate: number;
  fraud_review_rate: number;
  fraud_miss_rate: number;
  legitimate_allow_rate: number;
  legitimate_review_rate: number;
  legitimate_block_rate: number;
  manual_review_rate: number;
  block_rate: number;
  review_precision: number;
  block_precision: number;
  threshold_used: number;
  generated_at: string;
}

export interface RecommendedThresholds {
  review_rule_risk_threshold: number;
  review_combined_risk_threshold: number;
  block_combined_risk_threshold: number;
}

export interface ParetoOption {
  total_transactions: number;
  fraud_count: number;
  legitimate_count: number;
  decision_counts: DecisionCounts;
  decision_by_true_label: DecisionByTrueLabel;
  fraud_capture_rate: number;
  fraud_block_rate: number;
  fraud_review_rate: number;
  fraud_miss_rate: number;
  legitimate_allow_rate: number;
  legitimate_review_rate: number;
  legitimate_block_rate: number;
  manual_review_rate: number;
  block_rate: number;
  review_precision: number;
  block_precision: number;
  threshold_used: number;
  generated_at: string;
}

export interface PolicyRecommendation {
  recommended_thresholds: RecommendedThresholds;
  metrics: PolicyMetrics;
  meets_constraints: boolean;
  constraint_failures: string[];
  pareto_options: {
    [key: string]: ParetoOption;
  };
  explanation?: string;
  generated_at: string;
}

export interface RuleFlagStats {
  total_flagged: number;
  fraud_flagged: number;
  legitimate_flagged: number;
  precision: number;
}

export interface RuleDiagnostics {
  total_reviews: number;
  fraud_reviews: number;
  legitimate_reviews: number;
  review_precision: number;
  false_review_count: number;
  top_false_review_rule_flags: {
    [key: string]: number;
  };
  decision_counts_by_transaction_type: {
    [key: string]: DecisionCounts;
  };
  review_rate_by_transaction_type: {
    [key: string]: number;
  };
  fraud_capture_by_transaction_type: {
    [key: string]: number;
  };
  rule_flag_precision: {
    [key: string]: RuleFlagStats;
  };
  rule_score_bins: {
    [key: string]: {
      total: number;
      fraud: number;
      legitimate: number;
      fraud_rate: number;
      review_rate: number;
    };
  };
}

export interface ErrorSummary {
  count: number;
  average_fraud_probability: number;
  average_rule_risk_score: number;
  common_transaction_types: {
    [key: string]: number;
  };
  common_rule_flags: {
    [key: string]: number;
  };
}

export interface ErrorAnalysis {
  total_errors: number;
  missed_fraud_count: number;
  false_block_count: number;
  false_review_count: number;
  missed_fraud_rate: number;
  false_block_rate: number;
  false_review_rate: number;
  missed_fraud_summary: ErrorSummary;
  false_block_summary: ErrorSummary;
  false_review_summary: ErrorSummary;
  generated_at: string;
}

// API Base URL from Vite Env Config
const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

export async function getHealth(): Promise<{ status: string; service: string; model_loaded: boolean }> {
  const res = await fetch(`${BASE_URL}/health`);
  if (!res.ok) throw new Error('API server returned error');
  return res.json();
}

export async function getPolicyMetrics(): Promise<PolicyMetrics> {
  const res = await fetch(`${BASE_URL}/policy-metrics`);
  if (!res.ok) throw new Error('API server returned error');
  return res.json();
}

export async function getPolicyRecommendation(): Promise<PolicyRecommendation> {
  const res = await fetch(`${BASE_URL}/policy-recommendation`);
  if (!res.ok) throw new Error('API server returned error');
  return res.json();
}

export async function getRuleDiagnostics(): Promise<RuleDiagnostics> {
  const res = await fetch(`${BASE_URL}/rule-diagnostics`);
  if (!res.ok) throw new Error('API server returned error');
  return res.json();
}

export async function getErrorAnalysis(): Promise<ErrorAnalysis> {
  const res = await fetch(`${BASE_URL}/error-analysis`);
  if (!res.ok) throw new Error('API server returned error');
  return res.json();
}

export async function predictTransaction(payload: TransactionInput): Promise<PredictionResponse> {
  const res = await fetch(`${BASE_URL}/predict`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errorText = await res.text();
    throw new Error(errorText || 'Prediction request failed');
  }
  return res.json();
}

/**
 * Local simulation execution fallback (identical to Python V2 rule logic)
 */
export function simulateLocalPrediction(tx: TransactionInput): PredictionResponse {
  const { amount, oldbalanceOrg, newbalanceOrig, oldbalanceDest, newbalanceDest, type, isFlaggedFraud } = tx;
  const txType = type.toUpperCase();
  
  const isTransfer = txType === 'TRANSFER';
  const isCashOut = txType === 'CASH_OUT';
  const isRiskyType = isTransfer || isCashOut;

  const maxToleranceOrg = Math.max(1.0, oldbalanceOrg * 0.01);
  const senderDrainedExact = amount > 0 && oldbalanceOrg > 0 && newbalanceOrig === 0 && Math.abs(amount - oldbalanceOrg) <= maxToleranceOrg;
  const senderDrainedToZero = amount > 0 && oldbalanceOrg > 0 && newbalanceOrig === 0;
  const destinationZeroToPositive = amount > 0 && oldbalanceDest === 0 && newbalanceDest > 0;
  const highAmount = amount >= 100000;
  const balanceDeltaMatchesAmount = amount > 0 && Math.abs(oldbalanceOrg - newbalanceOrig - amount) <= Math.max(1.0, amount * 0.01);
  const destinationDeltaMatchesAmount = amount > 0 && Math.abs(newbalanceDest - oldbalanceDest - amount) <= Math.max(1.0, amount * 0.01);

  let ruleRiskScore = 0.0;
  const ruleReasons: string[] = [];

  if (isFlaggedFraud === 1) {
    ruleRiskScore += 0.85;
    ruleReasons.push("Transaction was explicitly flagged as suspicious by upstream source.");
  }

  if (isRiskyType) {
    ruleRiskScore += 0.10;
    
    if (senderDrainedExact) {
      ruleRiskScore += 0.45;
      ruleReasons.push("Risky transaction type: Sender account drained exactly matching the transaction amount.");
    } else if (senderDrainedToZero) {
      ruleRiskScore += 0.25;
      ruleReasons.push("Risky transaction type: Sender account balance reduced to zero.");
    }
    
    if (destinationZeroToPositive) {
      ruleRiskScore += 0.10;
      ruleReasons.push("Risky transaction type: Funds sent to a destination account with a zero opening balance.");
    }
    
    if (senderDrainedExact && highAmount) {
      ruleRiskScore += 0.15;
      ruleReasons.push("Risky transaction type: Sender account drained with exact high amount match.");
    }
    
    if (senderDrainedExact && destinationZeroToPositive) {
      ruleRiskScore += 0.15;
      ruleReasons.push("Risky transaction type: Sender drained to exactly zero, funds sent to new zero-balance destination.");
    }
  }

  if (highAmount) {
    ruleRiskScore += 0.05;
  }

  ruleRiskScore = Math.min(ruleRiskScore, 1.0);
  ruleRiskScore = Math.round(ruleRiskScore * 1000000) / 1000000;

  // Approximate ML Probability
  let fraudProbability = 0.01;
  if (isFlaggedFraud === 1) {
    fraudProbability = 0.95;
  } else if (isTransfer && senderDrainedExact && amount > 200000) {
    fraudProbability = 0.985;
  } else if (isCashOut && oldbalanceOrg > 0 && newbalanceOrig === 0 && amount > 150000) {
    fraudProbability = 0.942;
  } else if (txType === 'PAYMENT' && amount < 15000) {
    fraudProbability = 0.003;
  } else {
    if (isRiskyType) {
      fraudProbability += 0.15;
      if (senderDrainedToZero) fraudProbability += 0.20;
      if (destinationZeroToPositive) fraudProbability += 0.10;
      if (amount > 100000) fraudProbability += 0.25;
      if (amount > 500000) fraudProbability += 0.25;
      if (!balanceDeltaMatchesAmount) fraudProbability += 0.15;
      if (!destinationDeltaMatchesAmount) fraudProbability += 0.10;
    } else {
      if (amount > 250000) fraudProbability += 0.10;
    }
  }

  fraudProbability = Math.min(Math.max(fraudProbability, 0.001), 0.999);
  fraudProbability = Math.round(fraudProbability * 1000) / 1000;

  const combinedRisk = Math.min(Math.max(fraudProbability, ruleRiskScore), 1.0);
  const thresholdUsed = 0.55;
  const modelPrediction = fraudProbability >= thresholdUsed ? 'fraud' : 'legitimate';

  let riskLevel: 'low' | 'medium' | 'high' | 'critical' = 'low';
  if (combinedRisk < 0.25) riskLevel = 'low';
  else if (combinedRisk < 0.55) riskLevel = 'medium';
  else if (combinedRisk < 0.80) riskLevel = 'high';
  else riskLevel = 'critical';

  const reviewRuleRiskThreshold = 0.55;
  const reviewCombinedRiskThreshold = 0.55;
  const blockCombinedRiskThreshold = 0.80;

  let decision: 'allow' | 'review' | 'block' = 'allow';
  const decisionBasis: string[] = [];
  const reasons: string[] = [];

  reasons.push(`ML model fraud probability (${(fraudProbability * 100).toFixed(1)}%) vs decision threshold (${(thresholdUsed * 100).toFixed(0)}%).`);
  ruleReasons.forEach(r => reasons.push(r));

  if (modelPrediction === 'fraud' && combinedRisk >= blockCombinedRiskThreshold) {
    decision = 'block';
    decisionBasis.push(`ML model classified transaction as fraud (p=${(fraudProbability * 100).toFixed(1)}%).`);
    decisionBasis.push(`Combined risk score (${combinedRisk.toFixed(2)}) meets the block threshold (>=${blockCombinedRiskThreshold.toFixed(2)}).`);
    reasons.push("High fraud likelihood combines with risk policy to block transaction automatically.");
  } else if (modelPrediction === 'fraud') {
    decision = 'review';
    decisionBasis.push(`ML model classified transaction as fraud (p=${(fraudProbability * 100).toFixed(1)}%).`);
    decisionBasis.push(`Combined risk score (${combinedRisk.toFixed(2)}) is below the block threshold; routing to review.`);
  } else if (ruleRiskScore >= reviewRuleRiskThreshold) {
    decision = 'review';
    decisionBasis.push(`Rule-based risk score (${ruleRiskScore.toFixed(2)}) is high (>=${reviewRuleRiskThreshold.toFixed(2)}) despite a low ML probability.`);
    decisionBasis.push("Model probability is below the fraud threshold, but rule-based checks indicate manual review.");
  } else if (combinedRisk >= reviewCombinedRiskThreshold) {
    decision = 'review';
    decisionBasis.push(`Combined risk score (${combinedRisk.toFixed(2)}) meets the review threshold (>=${reviewCombinedRiskThreshold.toFixed(2)}).`);
  } else {
    decision = 'allow';
    if (ruleRiskScore < 0.25) {
      decisionBasis.push(`ML probability (${(fraudProbability * 100).toFixed(1)}%) is below the fraud threshold and rule risk (${ruleRiskScore.toFixed(2)}) is low. No escalation required.`);
    } else {
      decisionBasis.push(`ML probability (${(fraudProbability * 100).toFixed(1)}%) is below the fraud threshold and rule risk (${ruleRiskScore.toFixed(2)}) is elevated but below review threshold. No escalation required.`);
    }
  }

  return {
    model_prediction: modelPrediction,
    fraud_probability: fraudProbability,
    rule_risk_score: ruleRiskScore,
    risk_level: riskLevel,
    decision,
    threshold_used: thresholdUsed,
    reasons,
    decision_basis: decisionBasis
  };
}
