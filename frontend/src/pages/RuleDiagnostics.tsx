import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, Layers } from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  Cell 
} from 'recharts';
import type { RuleDiagnostics as RuleDiagnosticsType } from '../lib/api';
import { RuleDiagnosticsPanel } from '../components/RuleDiagnosticsPanel';
import { formatNumber, formatPercent } from '../lib/format';

interface RuleDiagnosticsProps {
  diagnostics: RuleDiagnosticsType;
}

export const RuleDiagnostics: React.FC<RuleDiagnosticsProps> = ({ diagnostics }) => {
  const { 
    top_false_review_rule_flags, 
    decision_counts_by_transaction_type,
    review_rate_by_transaction_type
  } = diagnostics;

  const falseReviewDriversData = Object.entries(top_false_review_rule_flags)
    .map(([flag, count]) => ({
      flag: flag.replace(/_/g, ' '),
      count,
    }))
    .sort((a, b) => b.count - a.count);

  const txTypeData = Object.entries(decision_counts_by_transaction_type).map(([type, counts]) => {
    const total = counts.allow + counts.review + counts.block;
    return {
      type,
      allow: counts.allow,
      review: counts.review,
      block: counts.block,
      total,
      reviewRate: review_rate_by_transaction_type[type] || 0
    };
  });

  const containerVariants = {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { staggerChildren: 0.05 } }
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
      {/* Alert Header */}
      <motion.div 
        variants={itemVariants} 
        className="p-5 rounded-2xl bg-amber-50 border border-amber-100 flex gap-4 border-l-4 border-l-amber-500 shadow-sm"
      >
        <AlertTriangle className="w-6 h-6 text-amber-500 shrink-0 mt-0.5" />
        <div>
          <h4 className="text-xs font-bold text-slate-900 mb-1.5 font-display uppercase tracking-wider">
            Rule Diagnostics Alert: Broad Rule Redundancy
          </h4>
          <p className="text-[11px] text-slate-600 leading-relaxed font-sans font-medium">
            Analysis reveals that broad transactional rules are the primary drivers of false reviews. Specifically, transactions marked as <code className="text-amber-600 font-medium px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200">is_cash_out</code> combined with simple balance changes (<code className="text-slate-700 font-medium px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200">sender_drained_to_zero</code> and <code className="text-slate-700 font-medium px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200">destination_delta_matches_amount</code>) triggered <span className="text-slate-900 font-semibold">{diagnostics.false_review_count} false reviews</span>. These patterns are common in legitimate everyday transactions. V2 Policy mitigates this by requiring compound criteria or elevated ML model scores to prompt reviews.
          </p>
        </div>
      </motion.div>

      {/* Grid: Charts vs Tx Types */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Chart */}
        <motion.div variants={itemVariants} className="lg:col-span-7 bg-white border border-slate-200 shadow-sm rounded-2xl p-6 flex flex-col h-[400px]">
          <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-4 font-display flex items-center gap-2.5">
            <span className="h-1.5 w-1.5 rounded-full bg-amber-500 shadow-[0_0_8px_rgba(245,158,11,0.5)]" />
            False Alarm Rule Drivers (Counts)
          </h3>
          <div className="flex-1 min-h-0">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart 
                data={falseReviewDriversData} 
                layout="vertical"
                margin={{ top: 10, right: 20, left: 40, bottom: 5 }}
              >
                <defs>
                  <linearGradient id="diagAmberGrad" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#D97706" stopOpacity={0.15} />
                    <stop offset="100%" stopColor="#D97706" stopOpacity={0.8} />
                  </linearGradient>
                  <linearGradient id="diagIndigoGrad" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#2563EB" stopOpacity={0.15} />
                    <stop offset="100%" stopColor="#2563EB" stopOpacity={0.8} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
                <XAxis type="number" stroke="#475569" fontSize={9} tickLine={false} axisLine={false} />
                <YAxis type="category" dataKey="flag" stroke="#475569" fontSize={9} width={130} tickLine={false} axisLine={false} />
                <Tooltip 
                  contentStyle={{ 
                    background: '#FFFFFF', 
                    borderColor: '#E2E8F0', 
                    borderRadius: '14px',
                    boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
                    fontFamily: 'Outfit, sans-serif'
                  }}
                  labelStyle={{ color: '#0F172A', fontWeight: 'bold' }}
                  itemStyle={{ fontSize: '11px', color: '#475569' }}
                />
                <Bar dataKey="count" radius={[0, 4, 4, 0]} maxBarSize={20}>
                  {falseReviewDriversData.map((_, index) => (
                    <Cell 
                      key={`cell-${index}`} 
                      fill={index < 2 ? 'url(#diagAmberGrad)' : 'url(#diagIndigoGrad)'} 
                      stroke={index < 2 ? '#D97706' : '#2563EB'}
                      strokeWidth={1}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        {/* Right Tx Type Analysis */}
        <motion.div variants={itemVariants} className="lg:col-span-5 bg-white rounded-2xl p-6 flex flex-col h-[400px] justify-between border border-slate-200 shadow-sm border-l-4 border-l-brand-blue">
          <div>
            <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-1.5 font-display flex items-center gap-2.5">
              <Layers className="w-4.5 h-4.5 text-brand-blue" />
              Transaction Type Breakdowns
            </h3>
            <p className="text-xs text-slate-500 mb-4 font-light leading-relaxed">
              Review rates and capture statistics aggregated across simulation channels.
            </p>

            <div className="flex flex-col gap-2.5 overflow-y-auto max-h-[250px] pr-1">
              {txTypeData.map((tx) => (
                <div key={tx.type} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 flex flex-col gap-2 hover:border-slate-300 transition-all">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-bold text-slate-900">{tx.type}</span>
                    <span className="text-[10px] font-bold text-slate-600 bg-white border-slate-200 border px-1.5 py-0.5 rounded">
                      Total: {formatNumber(tx.total)}
                    </span>
                  </div>
                  <div className="grid grid-cols-3 gap-1.5 text-center text-[10px] text-slate-500">
                    <div className="bg-white border border-emerald-100 py-1 rounded">
                      <span className="block font-bold text-emerald-600">{formatNumber(tx.allow)}</span>
                      <span className="text-[9px] text-slate-500">Allowed</span>
                    </div>
                    <div className="bg-white border border-amber-100 py-1 rounded">
                      <span className="block font-bold text-amber-600">{formatNumber(tx.review)}</span>
                      <span className="text-[9px] text-slate-500">Review</span>
                    </div>
                    <div className="bg-white border border-red-100 py-1 rounded">
                      <span className="block font-bold text-red-600">{formatNumber(tx.block)}</span>
                      <span className="text-[9px] text-slate-500">Blocked</span>
                    </div>
                  </div>
                  <div className="flex justify-between items-center text-[10px] text-slate-500 font-medium pt-0.5">
                    <span>Manual Escalation Rate:</span>
                    <span className="font-bold text-slate-900">{formatPercent(tx.reviewRate)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </motion.div>
      </div>

      {/* Diagnostics Panel Table */}
      <motion.div variants={itemVariants}>
        <RuleDiagnosticsPanel diagnostics={diagnostics} />
      </motion.div>
    </motion.div>
  );
};

