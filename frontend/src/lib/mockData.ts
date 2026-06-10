import type { PolicyMetrics, PolicyRecommendation, RuleDiagnostics, ErrorAnalysis } from './api';

export const mockPolicyMetrics: PolicyMetrics = {
  total_transactions: 51620,
  fraud_count: 1643,
  legitimate_count: 49977,
  decision_counts: {
    allow: 49880,
    review: 295,
    block: 1445,
  },
  decision_by_true_label: {
    fraud: {
      allow: 14,
      review: 188,
      block: 1441,
    },
    legitimate: {
      allow: 49866,
      review: 107,
      block: 4,
    },
  },
  fraud_capture_rate: 0.9914790018259282,
  fraud_block_rate: 0.877054169202678,
  fraud_review_rate: 0.11442483262325015,
  fraud_miss_rate: 0.00852099817407182,
  legitimate_allow_rate: 0.9977789783300318,
  legitimate_review_rate: 0.002140984853032395,
  legitimate_block_rate: 0.00008003681693579046,
  manual_review_rate: 0.005714839209608679,
  block_rate: 0.027993025958930648,
  review_precision: 0.6372881355932203,
  block_precision: 0.9972318339100346,
  threshold_used: 0.98,
  generated_at: "2026-06-10T11:14:10Z"
};

export const mockPolicyRecommendation: PolicyRecommendation = {
  recommended_thresholds: {
    review_rule_risk_threshold: 0.55,
    review_combined_risk_threshold: 0.55,
    block_combined_risk_threshold: 0.80,
  },
  metrics: mockPolicyMetrics,
  meets_constraints: true,
  constraint_failures: [],
  pareto_options: {
    "best_lowest_manual_review_with_capture_98": {
      total_transactions: 51620,
      fraud_count: 1643,
      legitimate_count: 49977,
      decision_counts: { allow: 49962, review: 213, block: 1445 },
      decision_by_true_label: {
        fraud: { allow: 30, review: 172, block: 1441 },
        legitimate: { allow: 49932, review: 41, block: 4 },
      },
      fraud_capture_rate: 0.9817407181984176,
      fraud_block_rate: 0.877054169202678,
      fraud_review_rate: 0.1046865489957395,
      fraud_miss_rate: 0.018259281801582473,
      legitimate_allow_rate: 0.9990995858094723,
      legitimate_review_rate: 0.0008203773735918523,
      legitimate_block_rate: 0.00008003681693579046,
      manual_review_rate: 0.004126307632700504,
      block_rate: 0.027993025958930648,
      review_precision: 0.8075117370892019,
      block_precision: 0.9972318339100346,
      threshold_used: 0.0,
      generated_at: "2026-06-10T11:14:13Z",
    },
    "best_lowest_manual_review_with_capture_95": {
      total_transactions: 51620,
      fraud_count: 1643,
      legitimate_count: 49977,
      decision_counts: { allow: 49962, review: 213, block: 1445 },
      decision_by_true_label: {
        fraud: { allow: 30, review: 172, block: 1441 },
        legitimate: { allow: 49932, review: 41, block: 4 },
      },
      fraud_capture_rate: 0.9817407181984176,
      fraud_block_rate: 0.877054169202678,
      fraud_review_rate: 0.1046865489957395,
      fraud_miss_rate: 0.018259281801582473,
      legitimate_allow_rate: 0.9990995858094723,
      legitimate_review_rate: 0.0008203773735918523,
      legitimate_block_rate: 0.00008003681693579046,
      manual_review_rate: 0.004126307632700504,
      block_rate: 0.027993025958930648,
      review_precision: 0.8075117370892019,
      block_precision: 0.9972318339100346,
      threshold_used: 0.0,
      generated_at: "2026-06-10T11:14:13Z",
    },
    "best_highest_review_precision": {
      total_transactions: 51620,
      fraud_count: 1643,
      legitimate_count: 49977,
      decision_counts: { allow: 49962, review: 213, block: 1445 },
      decision_by_true_label: {
        fraud: { allow: 30, review: 172, block: 1441 },
        legitimate: { allow: 49932, review: 41, block: 4 },
      },
      fraud_capture_rate: 0.9817407181984176,
      fraud_block_rate: 0.877054169202678,
      fraud_review_rate: 0.1046865489957395,
      fraud_miss_rate: 0.018259281801582473,
      legitimate_allow_rate: 0.9990995858094723,
      legitimate_review_rate: 0.0008203773735918523,
      legitimate_block_rate: 0.00008003681693579046,
      manual_review_rate: 0.004126307632700504,
      block_rate: 0.027993025958930648,
      review_precision: 0.8075117370892019,
      block_precision: 0.9972318339100346,
      threshold_used: 0.0,
      generated_at: "2026-06-10T11:14:13Z",
    },
    "best_block_precision": {
      total_transactions: 51620,
      fraud_count: 1643,
      legitimate_count: 49977,
      decision_counts: { allow: 49880, review: 295, block: 1445 },
      decision_by_true_label: {
        fraud: { allow: 14, review: 188, block: 1441 },
        legitimate: { allow: 49866, review: 107, block: 4 },
      },
      fraud_capture_rate: 0.9914790018259282,
      fraud_block_rate: 0.877054169202678,
      fraud_review_rate: 0.11442483262325015,
      fraud_miss_rate: 0.00852099817407182,
      legitimate_allow_rate: 0.9977789783300318,
      legitimate_review_rate: 0.002140984853032395,
      legitimate_block_rate: 0.00008003681693579046,
      manual_review_rate: 0.005714839209608679,
      block_rate: 0.027993025958930648,
      review_precision: 0.6372881355932203,
      block_precision: 0.9972318339100346,
      threshold_used: 0.0,
      generated_at: "2026-06-10T11:14:12Z",
    },
    "best_overall_score": {
      total_transactions: 51620,
      fraud_count: 1643,
      legitimate_count: 49977,
      decision_counts: { allow: 49880, review: 295, block: 1445 },
      decision_by_true_label: {
        fraud: { allow: 14, review: 188, block: 1441 },
        legitimate: { allow: 49866, review: 107, block: 4 },
      },
      fraud_capture_rate: 0.9914790018259282,
      fraud_block_rate: 0.877054169202678,
      fraud_review_rate: 0.11442483262325015,
      fraud_miss_rate: 0.00852099817407182,
      legitimate_allow_rate: 0.9977789783300318,
      legitimate_review_rate: 0.002140984853032395,
      legitimate_block_rate: 0.00008003681693579046,
      manual_review_rate: 0.005714839209608679,
      block_rate: 0.027993025958930648,
      review_precision: 0.6372881355932203,
      block_precision: 0.9972318339100346,
      threshold_used: 0.0,
      generated_at: "2026-06-10T11:14:12Z",
    }
  },
  generated_at: "2026-06-10T11:14:26Z",
  explanation: "Policy calibrated to balance high fraud capture (>= 98%) while minimizing operational manual review workload constraints."
};

export const mockRuleDiagnostics: RuleDiagnostics = {
  total_reviews: 295,
  fraud_reviews: 188,
  legitimate_reviews: 107,
  review_precision: 0.6372881355932203,
  false_review_count: 107,
  top_false_review_rule_flags: {
    "is_risky_type": 107,
    "is_cash_out": 106,
    "sender_drained_to_zero": 104,
    "destination_delta_matches_amount": 98,
    "high_amount": 55,
    "destination_zero_to_positive": 27,
    "balance_delta_matches_amount": 15,
    "sender_drained_exact": 14,
    "amount_close_to_oldbalance_org": 14,
    "is_transfer": 1
  },
  decision_counts_by_transaction_type: {
    "CASH_OUT": { allow: 17454, block: 633, review: 286 },
    "OTHER": { allow: 28157, block: 0, review: 0 },
    "TRANSFER": { allow: 4269, block: 812, review: 9 }
  },
  review_rate_by_transaction_type: {
    "OTHER": 0.0,
    "CASH_OUT": 0.015566320143689109,
    "TRANSFER": 0.001768172888015717
  },
  fraud_capture_by_transaction_type: {
    "OTHER": 0.0,
    "CASH_OUT": 0.9865853658536585,
    "TRANSFER": 0.9963547995139733
  },
  rule_flag_precision: {
    "is_risky_type": { total_flagged: 23463, fraud_flagged: 1643, legitimate_flagged: 21820, precision: 0.07002514597451306 },
    "is_transfer": { total_flagged: 5090, fraud_flagged: 823, legitimate_flagged: 4267, precision: 0.16168958742632614 },
    "is_cash_out": { total_flagged: 18373, fraud_flagged: 820, legitimate_flagged: 17553, precision: 0.04463070810428346 },
    "is_flagged_by_source": { total_flagged: 3, fraud_flagged: 3, legitimate_flagged: 0, precision: 1.0 },
    "sender_drained_exact": { total_flagged: 1641, fraud_flagged: 1609, legitimate_flagged: 32, precision: 0.9804996953077392 },
    "sender_drained_to_zero": { total_flagged: 13626, fraud_flagged: 1610, legitimate_flagged: 12016, precision: 0.11815646558050785 },
    "destination_zero_to_positive": { total_flagged: 3378, fraud_flagged: 255, legitimate_flagged: 3123, precision: 0.07548845470692718 },
    "high_amount": { total_flagged: 23634, fraud_flagged: 1282, legitimate_flagged: 22352, precision: 0.054243885927054245 },
    "amount_close_to_oldbalance_org": { total_flagged: 1680, fraud_flagged: 1611, legitimate_flagged: 69, precision: 0.9589285714285715 },
    "amount_equals_oldbalance_org": { total_flagged: 1611, fraud_flagged: 1611, legitimate_flagged: 0, precision: 1.0 },
    "balance_delta_matches_amount": { total_flagged: 12308, fraud_flagged: 1630, legitimate_flagged: 10678, precision: 0.13243418914527136 },
    "destination_delta_matches_amount": { total_flagged: 20814, fraud_flagged: 788, legitimate_flagged: 20026, precision: 0.03785913327567983 }
  },
  rule_score_bins: {
    "0.00-0.25": { total: 40437, fraud: 28, legitimate: 40409, fraud_rate: 0.0006924351460296264, review_rate: 0.00007418947993174568 },
    "0.25-0.55": { total: 10867, fraud: 1303, legitimate: 9564, fraud_rate: 0.11990429741418974, review_rate: 0.019876690899052175 },
    "0.55-0.80": { total: 313, fraud: 309, legitimate: 4, fraud_rate: 0.987220447284345, review_rate: 0.24281150159744408 },
    "0.80-1.00": { total: 3, fraud: 3, legitimate: 0, fraud_rate: 1.0, review_rate: 0.0 }
  }
};

export const mockErrorAnalysis: ErrorAnalysis = {
  total_errors: 125,
  missed_fraud_count: 14,
  false_block_count: 4,
  false_review_count: 107,
  missed_fraud_rate: 0.00027121270825261525,
  false_block_rate: 0.00007748934521503293,
  false_review_rate: 0.002072839984502131,
  missed_fraud_summary: {
    count: 14,
    average_fraud_probability: 0.21528344671201813,
    average_rule_risk_score: 0.26785714285714285,
    common_transaction_types: { "TRANSFER": 3, "CASH_OUT": 11 },
    common_rule_flags: {
      "is_risky_type": 14,
      "is_cash_out": 11,
      "high_amount": 10,
      "destination_delta_matches_amount": 10,
      "sender_drained_to_zero": 7,
      "destination_zero_to_positive": 7,
      "sender_drained_exact": 6,
      "amount_close_to_oldbalance_org": 6,
      "amount_equals_oldbalance_org": 6,
      "balance_delta_matches_amount": 6,
      "is_transfer": 3
    }
  },
  false_block_summary: {
    count: 4,
    average_fraud_probability: 0.9897916666666667,
    average_rule_risk_score: 0.3625,
    common_transaction_types: { "CASH_OUT": 4 },
    common_rule_flags: {
      "is_risky_type": 4,
      "is_cash_out": 4,
      "sender_drained_to_zero": 4,
      "destination_delta_matches_amount": 4,
      "sender_drained_exact": 3,
      "high_amount": 3,
      "amount_close_to_oldbalance_org": 3,
      "balance_delta_matches_amount": 3,
      "destination_zero_to_positive": 2
    }
  },
  false_review_summary: {
    count: 107,
    average_fraud_probability: 0.7366865450229936,
    average_rule_risk_score: 0.392056074766355,
    common_transaction_types: { "TRANSFER": 1, "CASH_OUT": 106 },
    common_rule_flags: {
      "is_risky_type": 107,
      "is_cash_out": 106,
      "sender_drained_to_zero": 104,
      "destination_delta_matches_amount": 98,
      "high_amount": 55,
      "destination_zero_to_positive": 27,
      "balance_delta_matches_amount": 15,
      "sender_drained_exact": 14,
      "amount_close_to_oldbalance_org": 14,
      "is_transfer": 1
    }
  },
  generated_at: "2026-06-10T11:14:26Z"
};
