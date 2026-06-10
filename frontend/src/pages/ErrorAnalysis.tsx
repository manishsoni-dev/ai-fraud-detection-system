import React from 'react';
import { motion } from 'framer-motion';
import { 
  TrendingDown, 
  Lock, 
  Search, 
  HelpCircle,
  AlertTriangle
} from 'lucide-react';
import { 
  PieChart, 
  Pie, 
  Cell, 
  ResponsiveContainer, 
  Tooltip, 
  Legend,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid
} from 'recharts';
import type { ErrorAnalysis as ErrorAnalysisType } from '../lib/api';
import { ErrorAnalysisPanel } from '../components/ErrorAnalysisPanel';

interface ErrorAnalysisProps {
  errorData: ErrorAnalysisType;
}

export const ErrorAnalysis: React.FC<ErrorAnalysisProps> = ({ errorData }) => {
  const { 
    total_errors, 
    missed_fraud_count, 
    false_block_count, 
    false_review_count,
    missed_fraud_summary,
    false_block_summary,
    false_review_summary
  } = errorData;

  const errorDistribution = [
    { name: 'False Reviews', value: false_review_count, color: '#D97706', grad: 'url(#pieReviewGrad)' },
    { name: 'Missed Frauds', value: missed_fraud_count, color: '#DC2626', grad: 'url(#pieMissedGrad)' },
    { name: 'False Blocks', value: false_block_count, color: '#2563EB', grad: 'url(#pieBlockGrad)' },
  ];

  const scoreComparisonData = [
    {
      name: 'Missed Frauds',
      'Avg ML Probability': parseFloat((missed_fraud_summary.average_fraud_probability * 100).toFixed(1)),
      'Avg Rule Risk Score': parseFloat((missed_fraud_summary.average_rule_risk_score * 100).toFixed(1)),
    },
    {
      name: 'False Blocks',
      'Avg ML Probability': parseFloat((false_block_summary.average_fraud_probability * 100).toFixed(1)),
      'Avg Rule Risk Score': parseFloat((false_block_summary.average_rule_risk_score * 100).toFixed(1)),
    },
    {
      name: 'False Reviews',
      'Avg ML Probability': parseFloat((false_review_summary.average_fraud_probability * 100).toFixed(1)),
      'Avg Rule Risk Score': parseFloat((false_review_summary.average_rule_risk_score * 100).toFixed(1)),
    }
  ];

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
      {/* Narrative block explaining why error analysis matters */}
      <motion.div 
        variants={itemVariants} 
        className="p-5 rounded-2xl bg-blue-50 border border-blue-100 flex gap-4 border-l-4 border-l-brand-blue shadow-sm"
      >
        <HelpCircle className="w-6 h-6 text-brand-blue shrink-0 mt-0.5" />
        <div>
          <h4 className="text-xs font-bold text-slate-900 mb-1.5 font-display uppercase tracking-wider">
            Why Error Analysis Matters
          </h4>
          <p className="text-[11px] text-slate-600 leading-relaxed font-sans font-medium">
            Machine learning classifiers make statistical tradeoffs. In fraud mitigation, **false blocks** cause user friction and customer support burden, while **missed frauds** directly lead to financial chargebacks. **Manual reviews** represent operational salary overhead. Diagnosing these errors enables policy tuning, boundary adjustment, and feature engineering to continuously harden the system.
          </p>
        </div>
      </motion.div>

      {/* KPI Cards Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
        <motion.div 
          variants={itemVariants} 
          className="bg-white rounded-2xl p-6 border border-slate-200 border-l-4 border-l-brand-blue shadow-sm overflow-hidden"
        >
          <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block mb-1">
            Total Operational Errors
          </span>
          <span className="text-3xl font-extrabold text-slate-900 tracking-tight font-display block mb-1">
            {total_errors}
          </span>
          <p className="text-[10px] text-slate-500 font-medium">
            Across 51,620 transactions (0.24% error rate)
          </p>
        </motion.div>

        <motion.div 
          variants={itemVariants} 
          className="bg-white rounded-2xl p-6 border border-slate-200 border-l-4 border-l-red-500 shadow-sm overflow-hidden"
        >
          <div className="flex justify-between items-center mb-1">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">
              Missed Frauds (Escapes)
            </span>
            <div className="p-1 rounded bg-red-500/10 border border-red-500/20 text-red-400">
              <TrendingDown className="w-3.5 h-3.5" />
            </div>
          </div>
          <span className="text-3xl font-extrabold text-red-400 tracking-tight font-display block mb-1">
            {missed_fraud_count}
          </span>
          <p className="text-[10px] text-slate-500 font-medium">
            Fraud allowed (0.85% miss rate)
          </p>
        </motion.div>

        <motion.div 
          variants={itemVariants} 
          className="bg-white rounded-2xl p-6 border border-slate-200 border-l-4 border-l-slate-400 shadow-sm overflow-hidden"
        >
          <div className="flex justify-between items-center mb-1">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">
              False Blocks
            </span>
            <div className="p-1 rounded bg-slate-100 border border-slate-200 text-slate-500">
              <Lock className="w-3.5 h-3.5" />
            </div>
          </div>
          <span className="text-3xl font-extrabold text-slate-900 tracking-tight font-display block mb-1">
            {false_block_count}
          </span>
          <p className="text-[10px] text-slate-500 font-medium">
            Legit blocked (0.01% false block rate)
          </p>
        </motion.div>

        <motion.div 
          variants={itemVariants} 
          className="bg-white rounded-2xl p-6 border border-slate-200 border-l-4 border-l-amber-500 shadow-sm overflow-hidden"
        >
          <div className="flex justify-between items-center mb-1">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block">
              False Reviews
            </span>
            <div className="p-1 rounded bg-amber-500/10 border border-amber-500/20 text-amber-400">
              <Search className="w-3.5 h-3.5 text-amber-400" />
            </div>
          </div>
          <span className="text-3xl font-extrabold text-amber-400 tracking-tight font-display block mb-1">
            {false_review_count}
          </span>
          <p className="text-[10px] text-slate-500 font-medium">
            Clean transactions reviewed (0.21% rate)
          </p>
        </motion.div>
      </div>

      {/* Visual Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Donut Chart */}
        <motion.div variants={itemVariants} className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm flex flex-col h-[380px]">
          <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-6 font-display flex items-center gap-2.5">
            <AlertTriangle className="w-4.5 h-4.5 text-brand-blue" />
            Error Category Composition
          </h3>
          <div className="flex-1 min-h-0 relative">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <defs>
                  <linearGradient id="pieReviewGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#D97706" stopOpacity={0.85} />
                    <stop offset="100%" stopColor="#D97706" stopOpacity={0.25} />
                  </linearGradient>
                  <linearGradient id="pieMissedGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#DC2626" stopOpacity={0.85} />
                    <stop offset="100%" stopColor="#DC2626" stopOpacity={0.25} />
                  </linearGradient>
                  <linearGradient id="pieBlockGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#2563EB" stopOpacity={0.85} />
                    <stop offset="100%" stopColor="#2563EB" stopOpacity={0.25} />
                  </linearGradient>
                </defs>
                <Pie
                  data={errorDistribution}
                  cx="50%"
                  cy="45%"
                  innerRadius={60}
                  outerRadius={85}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {errorDistribution.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.grad} stroke={entry.color} strokeWidth={1} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ 
                    background: '#090e1a', 
                    borderColor: 'rgba(255,255,255,0.06)', 
                    borderRadius: '14px',
                    boxShadow: '0 8px 30px rgba(0, 0, 0, 0.8), inset 0 1px 0 0 rgba(255, 255, 255, 0.05)',
                    fontFamily: 'Outfit, sans-serif'
                  }}
                  itemStyle={{ fontSize: '11px', color: '#cbd5e1' }}
                />
                <Legend 
                  verticalAlign="bottom" 
                  height={36} 
                  iconType="circle"
                  iconSize={8}
                  wrapperStyle={{ fontSize: '11px', fontFamily: 'Outfit, sans-serif' }}
                  formatter={(value, entry: any) => (
                    <span className="text-slate-500 font-semibold">
                      {value} ({entry.payload.value})
                    </span>
                  )}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        {/* Right: Score Comparisons */}
        <motion.div variants={itemVariants} className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm flex flex-col h-[380px]">
          <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-6 font-display flex items-center gap-2.5">
            <span className="h-1.5 w-1.5 rounded-full bg-brand-blue shadow-[0_0_8px_rgba(37,99,235,0.4)]" />
            Score Calibration at Error Points (%)
          </h3>
          <div className="flex-1 min-h-0">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={scoreComparisonData} margin={{ top: 10, right: 10, left: 10, bottom: 5 }}>
                <defs>
                  <linearGradient id="avgProbGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#2563EB" stopOpacity={0.8} />
                    <stop offset="100%" stopColor="#2563EB" stopOpacity={0.15} />
                  </linearGradient>
                  <linearGradient id="avgRuleGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#0d9488" stopOpacity={0.8} />
                    <stop offset="100%" stopColor="#0d9488" stopOpacity={0.15} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis 
                  dataKey="name" 
                  stroke="#475569" 
                  fontSize={10} 
                  tickLine={false} 
                  axisLine={false}
                  dy={6}
                />
                <YAxis 
                  stroke="#475569" 
                  fontSize={10} 
                  domain={[0, 100]} 
                  tickLine={false} 
                  axisLine={false}
                  dx={-6}
                />
                <Tooltip 
                  contentStyle={{ 
                    background: '#FFFFFF', 
                    borderColor: '#E2E8F0', 
                    borderRadius: '14px',
                    boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
                    fontFamily: 'Outfit, sans-serif'
                  }}
                  itemStyle={{ fontSize: '11px', color: '#475569' }}
                  labelStyle={{ color: '#0F172A', fontWeight: 'bold' }}
                />
                <Legend 
                  iconType="circle"
                  iconSize={8}
                  wrapperStyle={{ fontSize: '11px', fontFamily: 'Outfit, sans-serif', paddingTop: '10px' }} 
                />
                <Bar dataKey="Avg ML Probability" fill="url(#avgProbGrad)" stroke="#2563EB" strokeWidth={1} radius={[4, 4, 0, 0]} />
                <Bar dataKey="Avg Rule Risk Score" fill="url(#avgRuleGrad)" stroke="#0d9488" strokeWidth={1} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </motion.div>
      </div>

      {/* Detail drilldown panel */}
      <motion.div variants={itemVariants}>
        <ErrorAnalysisPanel errorData={errorData} />
      </motion.div>
    </motion.div>
  );
};

