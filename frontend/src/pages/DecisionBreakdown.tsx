import React from 'react';
import { motion } from 'framer-motion';
import type { PolicyMetrics } from '../lib/api';
import { 
  ShieldAlert, 
  ShieldCheck, 
  AlertCircle, 
  XOctagon, 
  EyeOff, 
  ThumbsUp
} from 'lucide-react';
import { DecisionVolumeChart, ProportionalDecisionChart } from '../components/DecisionChart';
import { formatNumber, formatPercent } from '../lib/format';

interface DecisionBreakdownProps {
  metrics: PolicyMetrics;
}

export const DecisionBreakdown: React.FC<DecisionBreakdownProps> = ({ metrics }) => {
  const { decision_counts, decision_by_true_label } = metrics;

  const totalFraud = decision_by_true_label.fraud.allow + decision_by_true_label.fraud.review + decision_by_true_label.fraud.block;
  const totalLegit = decision_by_true_label.legitimate.allow + decision_by_true_label.legitimate.review + decision_by_true_label.legitimate.block;

  const containerVariants = {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { staggerChildren: 0.05 } }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 15 },
    show: { opacity: 1, y: 0, transition: { duration: 0.3 } }
  };

  const cardConfig = [
    { 
      key: 'allow', 
      label: 'Allow Decisions', 
      count: decision_counts.allow, 
      rate: metrics.legitimate_allow_rate, 
      color: 'border-l-4 border-l-emerald-500 text-emerald-600',
      icon: ShieldCheck,
      desc: 'Transactions cleared automatically'
    },
    { 
      key: 'review', 
      label: 'Review Escalations', 
      count: decision_counts.review, 
      rate: metrics.manual_review_rate, 
      color: 'border-l-4 border-l-amber-500 text-amber-600',
      icon: AlertCircle,
      desc: 'Routed to security analyst queue'
    },
    { 
      key: 'block', 
      label: 'Auto-Block Executions', 
      count: decision_counts.block, 
      rate: metrics.block_rate, 
      color: 'border-l-4 border-l-red-500 text-red-600',
      icon: ShieldAlert,
      desc: 'Declined due to critical risk score'
    }
  ];

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="show"
      className="flex flex-col gap-8"
    >
      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {cardConfig.map((card) => {
          const Icon = card.icon;
          return (
            <motion.div
              key={card.key}
              variants={itemVariants}
              className={`bg-white border border-slate-200 shadow-sm rounded-2xl p-6 flex flex-col justify-between overflow-hidden ${card.color}`}
            >
              <div className="relative z-10 flex items-center justify-between mb-3">
                <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
                  {card.label}
                </span>
                <div className="p-1.5 rounded-lg bg-slate-50 border border-slate-200">
                  <Icon className="w-4.5 h-4.5" />
                </div>
              </div>
              <div className="relative z-10 text-3xl font-extrabold tracking-tight font-display text-slate-900 block mb-1">
                {formatNumber(card.count)}
              </div>
              <div className="relative z-10 flex items-center justify-between text-[10px] text-slate-500 font-medium mt-2">
                <span>{card.desc}</span>
                <span className="font-semibold text-slate-700 bg-slate-50 px-1.5 py-0.5 rounded border border-slate-200">
                  {formatPercent(card.rate)}
                </span>
              </div>
            </motion.div>
          );
        })}
      </div>

      {/* Visual Chart Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left Chart */}
        <motion.div variants={itemVariants} className="bg-white border border-slate-200 shadow-sm rounded-2xl p-6 flex flex-col h-[420px]">
          <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-6 flex items-center gap-2.5 font-display">
            <span className="h-1.5 w-1.5 rounded-full bg-brand-blue shadow-[0_0_8px_rgba(37,99,235,0.4)]" />
            Decision Distribution Volume
          </h3>
          <DecisionVolumeChart metrics={metrics} />
          <span className="text-[10px] text-slate-500 font-medium mt-3 text-center leading-relaxed">
            Note: Y-Axis uses logarithmic scale to make Manual Reviews ({decision_counts.review}) visible alongside Allowed ({formatNumber(decision_counts.allow)}).
          </span>
        </motion.div>

        {/* Right Chart */}
        <motion.div variants={itemVariants} className="bg-white border border-slate-200 shadow-sm rounded-2xl p-6 flex flex-col h-[420px]">
          <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-6 flex items-center gap-2.5 font-display">
            <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 shadow-[0_0_8px_rgba(99,102,241,0.5)]" />
            Decision Ratio by Ground Truth Label
          </h3>
          <ProportionalDecisionChart metrics={metrics} />
          <span className="text-[10px] text-slate-500 font-medium mt-3 text-center leading-relaxed">
            Normalized Stacked Chart: Represents percentage breakdown of Allow, Review, and Block decisions for each label.
          </span>
        </motion.div>
      </div>

      {/* Confusion Matrix / Ground Truth Decision Grid */}
      <motion.div variants={itemVariants} className="flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest flex items-center gap-2.5 font-display">
            <span className="h-1.5 w-1.5 rounded-full bg-brand-blue shadow-[0_0_8px_rgba(37,99,235,0.4)]" />
            Policy Decision Matrix (Ground Truth Map)
          </h3>
          <span className="text-[10px] text-slate-500 font-medium font-sans">
            Cross-referencing actual labels against engine action outputs
          </span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Actual Fraud Cards Group */}
          <div className="flex flex-col gap-4">
            <div className="flex items-center gap-2 px-1">
              <span className="h-2 w-2 rounded-full bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.5)]" />
              <h4 className="text-xs font-bold uppercase tracking-wider text-red-600 font-display">
                Actual Fraud Group <span className="text-slate-500 font-normal">({formatNumber(totalFraud)} cases)</span>
              </h4>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="bg-white shadow-sm border border-slate-200 rounded-xl p-4 flex flex-col justify-between border-l-4 border-l-red-500 min-h-[130px]">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-slate-500">Allowed</span>
                    <EyeOff className="w-3.5 h-3.5 text-red-500 shrink-0" />
                  </div>
                  <div className="text-xl font-extrabold text-slate-900 tracking-tight font-display">
                    {decision_by_true_label.fraud.allow}
                  </div>
                </div>
                <div className="mt-3">
                  <span className="px-1.5 py-0.5 rounded text-[9px] bg-red-500/10 border border-red-500/20 text-red-400 font-bold uppercase tracking-wider block text-center">
                    {((decision_by_true_label.fraud.allow / totalFraud) * 100).toFixed(2)}% MISSED FRAUD
                  </span>
                </div>
              </div>

              <div className="bg-white shadow-sm border border-slate-200 rounded-xl p-4 flex flex-col justify-between border-l-4 border-l-amber-500 min-h-[130px]">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-slate-500">Escalated</span>
                    <AlertCircle className="w-3.5 h-3.5 text-amber-500 shrink-0" />
                  </div>
                  <div className="text-xl font-extrabold text-slate-900 tracking-tight font-display">
                    {decision_by_true_label.fraud.review}
                  </div>
                </div>
                <div className="mt-3">
                  <span className="px-1.5 py-0.5 rounded text-[9px] bg-amber-500/10 border border-amber-500/20 text-amber-400 font-bold uppercase tracking-wider block text-center">
                    {((decision_by_true_label.fraud.review / totalFraud) * 100).toFixed(2)}% IN REVIEW
                  </span>
                </div>
              </div>

              <div className="bg-white shadow-sm border border-slate-200 rounded-xl p-4 flex flex-col justify-between border-l-4 border-l-emerald-500 min-h-[130px]">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-slate-500">Blocked</span>
                    <ShieldCheck className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                  </div>
                  <div className="text-xl font-extrabold text-slate-900 tracking-tight font-display">
                    {decision_by_true_label.fraud.block}
                  </div>
                </div>
                <div className="mt-3">
                  <span className="px-1.5 py-0.5 rounded text-[9px] bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 font-bold uppercase tracking-wider block text-center">
                    {((decision_by_true_label.fraud.block / totalFraud) * 100).toFixed(2)}% CAPTURED
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Actual Legitimate Cards Group */}
          <div className="flex flex-col gap-4">
            <div className="flex items-center gap-2 px-1">
              <span className="h-2 w-2 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
              <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-600 font-display">
                Actual Legitimate Group <span className="text-slate-500 font-normal">({formatNumber(totalLegit)} cases)</span>
              </h4>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="bg-white shadow-sm border border-slate-200 rounded-xl p-4 flex flex-col justify-between border-l-4 border-l-emerald-500 min-h-[130px]">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-slate-500">Allowed</span>
                    <ThumbsUp className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                  </div>
                  <div className="text-xl font-extrabold text-slate-900 tracking-tight font-display">
                    {formatNumber(decision_by_true_label.legitimate.allow)}
                  </div>
                </div>
                <div className="mt-3">
                  <span className="px-1.5 py-0.5 rounded text-[9px] bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 font-bold uppercase tracking-wider block text-center">
                    {((decision_by_true_label.legitimate.allow / totalLegit) * 100).toFixed(2)}% CLEAN APPROVED
                  </span>
                </div>
              </div>

              <div className="bg-white shadow-sm border border-slate-200 rounded-xl p-4 flex flex-col justify-between border-l-4 border-l-amber-500 min-h-[130px]">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-slate-500">Escalated</span>
                    <AlertCircle className="w-3.5 h-3.5 text-amber-500 shrink-0" />
                  </div>
                  <div className="text-xl font-extrabold text-slate-900 tracking-tight font-display">
                    {decision_by_true_label.legitimate.review}
                  </div>
                </div>
                <div className="mt-3">
                  <span className="px-1.5 py-0.5 rounded text-[9px] bg-amber-500/10 border border-amber-500/20 text-amber-400 font-bold uppercase tracking-wider block text-center">
                    {((decision_by_true_label.legitimate.review / totalLegit) * 100).toFixed(2)}% FALSE REVIEW
                  </span>
                </div>
              </div>

              <div className="bg-white shadow-sm border border-slate-200 rounded-xl p-4 flex flex-col justify-between border-l-4 border-l-red-500 min-h-[130px]">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-slate-500">Blocked</span>
                    <XOctagon className="w-3.5 h-3.5 text-red-500 shrink-0" />
                  </div>
                  <div className="text-xl font-extrabold text-slate-900 tracking-tight font-display">
                    {decision_by_true_label.legitimate.block}
                  </div>
                </div>
                <div className="mt-3">
                  <span className="px-1.5 py-0.5 rounded text-[9px] bg-red-500/10 border border-red-500/20 text-red-400 font-bold uppercase tracking-wider block text-center">
                    {((decision_by_true_label.legitimate.block / totalLegit) * 100).toFixed(2)}% FALSE BLOCK
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
};

