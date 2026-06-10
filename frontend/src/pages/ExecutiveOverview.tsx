import React from 'react';
import { motion } from 'framer-motion';
import { 
  ShieldCheck, 
  TrendingUp, 
  EyeOff, 
  ThumbsUp, 
  Search, 
  AlertTriangle,
  ArrowRightLeft,
  Calendar,
  Lock
} from 'lucide-react';
import type { PolicyMetrics } from '../lib/api';
import { KpiCard } from '../components/KpiCard';
import { formatNumber, formatPercent } from '../lib/format';

interface ExecutiveOverviewProps {
  metrics: PolicyMetrics;
}

export const ExecutiveOverview: React.FC<ExecutiveOverviewProps> = ({ metrics }) => {
  const containerVariants = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: {
        staggerChildren: 0.05
      }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 15 },
    show: { opacity: 1, y: 0, transition: { duration: 0.3 } }
  };

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="show"
      className="flex flex-col gap-8"
    >
      {/* 1. Core Volume Row */}
      <div>
        <h2 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-4 flex items-center gap-2.5 font-display">
          <span className="h-1.5 w-1.5 rounded-full bg-brand-blue shadow-[0_0_8px_rgba(99,102,241,0.5)]" />
          Core Volume Metrics
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <KpiCard
            title="Total Transactions"
            value={formatNumber(metrics.total_transactions)}
            desc="Processed in test cycle"
            icon={ArrowRightLeft}
            iconColor="text-indigo-400"
          />
          <KpiCard
            title="Total Fraud Detected"
            value={formatNumber(metrics.fraud_count)}
            desc={`Total incident frequency (${((metrics.fraud_count / metrics.total_transactions) * 100).toFixed(2)}%)`}
            icon={AlertTriangle}
            color="bg-red-500"
            iconColor="text-red-400"
          />
          <KpiCard
            title="Manual Review Queue"
            value={formatNumber(metrics.decision_counts.review)}
            desc={`Operational review load (${formatPercent(metrics.manual_review_rate)})`}
            icon={Search}
            color="bg-amber-500"
            iconColor="text-amber-400"
          />
        </div>
      </div>

      {/* 2. Model Accuracy Row */}
      <div>
        <h2 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-4 flex items-center gap-2.5 font-display">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
          Model Decision Accuracy
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <KpiCard
            title="Fraud Capture Rate"
            value={formatPercent(metrics.fraud_capture_rate)}
            desc="Percentage of fraud blocked/reviewed"
            progress={metrics.fraud_capture_rate}
            color="bg-emerald-500"
            icon={ShieldCheck}
            iconColor="text-emerald-400"
          />
          <KpiCard
            title="Fraud Miss Rate"
            value={formatPercent(metrics.fraud_miss_rate)}
            desc="Undetected fraud (missed)"
            progress={metrics.fraud_miss_rate}
            color="bg-red-500"
            icon={EyeOff}
            iconColor="text-red-400"
          />
          <KpiCard
            title="Block Precision"
            value={formatPercent(metrics.block_precision)}
            desc="Auto-block accuracy (low false positives)"
            progress={metrics.block_precision}
            color="bg-indigo-500"
            icon={Lock}
            iconColor="text-indigo-400"
          />
        </div>
      </div>

      {/* 3. Operational Workload Row */}
      <div>
        <h2 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-4 flex items-center gap-2.5 font-display">
          <span className="h-1.5 w-1.5 rounded-full bg-amber-500 shadow-[0_0_8px_rgba(245,158,11,0.5)]" />
          Operational Load Controls
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <KpiCard
            title="Manual Review Rate"
            value={formatPercent(metrics.manual_review_rate)}
            desc="Transaction manual escalation percentage"
            progress={metrics.manual_review_rate}
            progressScale={10} // visual scaling factor for low rates
            color="bg-amber-500"
            icon={Search}
            iconColor="text-amber-400"
          />
          <KpiCard
            title="Review Precision"
            value={formatPercent(metrics.review_precision)}
            desc="Fraud hit-rate inside manual reviews"
            progress={metrics.review_precision}
            color="bg-amber-400"
            icon={TrendingUp}
            iconColor="text-amber-400"
          />
          <KpiCard
            title="Legitimate Review Rate"
            value={formatPercent(metrics.legitimate_review_rate)}
            desc="False positive review rates"
            progress={metrics.legitimate_review_rate}
            progressScale={50} // visual scaling factor
            color="bg-slate-500"
            icon={ThumbsUp}
            iconColor="text-slate-400"
          />
        </div>
      </div>

      {/* Highlights */}
      <motion.div 
        variants={itemVariants}
        className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm border-l-4 border-l-brand-blue"
      >
        <div className="flex items-start gap-4">
          <div className="p-3 rounded-xl bg-blue-50 border border-brand-blue/20 text-brand-blue shrink-0 shadow-sm">
            <Calendar className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-slate-900 mb-1.5 font-display">
              Operational Impact Summary (Calibrated V2 Policy)
            </h3>
            <p className="text-slate-600 text-xs leading-relaxed font-sans font-medium">
              The risk engine is running at a calibrated decision threshold of <code className="text-brand-blue font-semibold px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200">0.55</code>. Compared to original metrics which suffered from a <code className="text-amber-600 font-semibold px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200">38.69%</code> review workload, this calibrated deployment cuts reviews down to just <code className="text-emerald-600 font-semibold px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200">{formatPercent(metrics.manual_review_rate)}</code>. The system maintains a high fraud capture rate of <code className="text-slate-900 font-semibold px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200">{formatPercent(metrics.fraud_capture_rate)}</code>, shielding the organization while maximizing analyst throughput.
            </p>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
};
