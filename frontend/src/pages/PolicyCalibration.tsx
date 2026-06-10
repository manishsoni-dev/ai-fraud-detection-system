import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { 
  Info,
  ChevronRight,
  TrendingUp,
  ShieldCheck,
  Search,
  Zap,
  Target
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  Legend 
} from 'recharts';
import type { PolicyRecommendation } from '../lib/api';
import { PolicyCard } from '../components/PolicyCard';
import { formatNumber, formatPercent } from '../lib/format';

interface PolicyCalibrationProps {
  recommendation: PolicyRecommendation;
}

export const PolicyCalibration: React.FC<PolicyCalibrationProps> = ({ recommendation }) => {
  const { recommended_thresholds, pareto_options, meets_constraints } = recommendation;
  const [selectedOptionKey, setSelectedOptionKey] = useState<string>('current');

  const getDisplayName = (key: string) => {
    switch (key) {
      case 'current': return 'Recommended Policy (Overall Best)';
      case 'best_lowest_manual_review_with_capture_98': return 'Min Workload (98% Capture)';
      case 'best_lowest_manual_review_with_capture_95': return 'Min Workload (95% Capture)';
      case 'best_highest_review_precision': return 'Max Review Precision';
      case 'best_block_precision': return 'Max Auto-Block Precision';
      case 'best_overall_score': return 'Balanced Score Model';
      default: return key.replace(/_/g, ' ');
    }
  };

  const getOptionDescription = (key: string) => {
    switch (key) {
      case 'current': 
        return 'Maximizes overall capture while keeping analyst workload below 0.60%. Ideal operating checkpoint.';
      case 'best_lowest_manual_review_with_capture_98': 
        return 'Guarantees 98% of fraud is caught while dropping the review rate to 0.41%. Saves analyst overhead.';
      case 'best_lowest_manual_review_with_capture_95': 
        return 'Guarantees 95% of fraud is caught. Operational workloads are minimized.';
      case 'best_highest_review_precision': 
        return 'Filters review candidates strictly so 80.75% of reviews are actual fraud, minimizing wasted audit hours.';
      case 'best_block_precision': 
        return 'Optimizes the block threshold so that auto-blocks are 99.72% accurate, preventing false customer insults.';
      case 'best_overall_score': 
        return 'Balanced threshold mapping using a composite index of review workload and capture speed.';
      default: 
        return 'Custom Pareto optimal calibration point.';
    }
  };

  const activeMetrics = selectedOptionKey === 'current' 
    ? recommendation.metrics 
    : pareto_options[selectedOptionKey];

  const comparisonChartData = [
    {
      name: 'Recommended',
      'Fraud Capture': parseFloat((recommendation.metrics.fraud_capture_rate * 100).toFixed(2)),
      'Review Rate': parseFloat((recommendation.metrics.manual_review_rate * 100).toFixed(2)),
      'Review Precision': parseFloat((recommendation.metrics.review_precision * 100).toFixed(2)),
    },
    ...Object.entries(pareto_options).map(([key, opt]) => ({
      name: getDisplayName(key).replace(' (Overall Best)', '').replace(' Precision', '').replace(' Model', ''),
      'Fraud Capture': parseFloat((opt.fraud_capture_rate * 100).toFixed(2)),
      'Review Rate': parseFloat((opt.manual_review_rate * 100).toFixed(2)),
      'Review Precision': parseFloat((opt.review_precision * 100).toFixed(2)),
    }))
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
      {/* Upper Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* Left Card: Active Thresholds */}
        <motion.div variants={itemVariants} className="lg:col-span-5 h-full">
          <PolicyCard thresholds={recommended_thresholds} meetsConstraints={meets_constraints} />
        </motion.div>

        {/* Right Card: Pareto Selector */}
        <motion.div variants={itemVariants} className="lg:col-span-7 flex flex-col">
          <div className="bg-white rounded-2xl p-6 flex-1 flex flex-col justify-between border border-slate-200 shadow-sm">
            <div>
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1.5 font-display flex items-center gap-2">
                <Target className="w-4.5 h-4.5 text-indigo-400" />
                Pareto Frontier Calibrations
              </h3>
              <p className="text-xs text-slate-500 mb-4 font-light leading-relaxed">
                Select different operating points from the policy search sweep to simulate workload variations.
              </p>

              <div className="flex flex-col gap-2 max-h-[300px] overflow-y-auto pr-1">
                <button
                  onClick={() => setSelectedOptionKey('current')}
                  className={`w-full text-left px-4 py-2.5 rounded-xl border flex items-center justify-between transition-all duration-200 group relative ${
                    selectedOptionKey === 'current'
                      ? 'bg-blue-50 border-brand-blue text-brand-blue shadow-sm'
                      : 'bg-white border-slate-200 text-slate-500 hover:border-brand-blue/40'
                  }`}
                >
                  <div className="max-w-[90%]">
                    <span className="text-xs font-bold text-slate-900 block mb-0.5 group-hover:text-brand-blue transition-colors">
                      {getDisplayName('current')}
                    </span>
                    <span className="text-[10px] font-medium text-slate-500 block line-clamp-1">
                      {getOptionDescription('current')}
                    </span>
                  </div>
                  <ChevronRight className="w-4 h-4 text-slate-500 shrink-0 group-hover:text-brand-blue transition-colors" />
                </button>

                {Object.keys(pareto_options).map((key) => (
                  <button
                    key={key}
                    onClick={() => setSelectedOptionKey(key)}
                    className={`w-full text-left px-4 py-2.5 rounded-xl border flex items-center justify-between transition-all duration-200 group relative ${
                      selectedOptionKey === key
                        ? 'bg-blue-50 border-brand-blue text-brand-blue shadow-sm'
                        : 'bg-white border-slate-200 text-slate-500 hover:border-brand-blue/40'
                    }`}
                  >
                    <div className="max-w-[90%]">
                      <span className="text-xs font-bold text-slate-900 block mb-0.5 group-hover:text-brand-blue transition-colors">
                        {getDisplayName(key)}
                      </span>
                      <span className="text-[10px] font-medium text-slate-500 block line-clamp-1">
                        {getOptionDescription(key)}
                      </span>
                    </div>
                    <ChevronRight className="w-4 h-4 text-slate-500 shrink-0 group-hover:text-brand-blue transition-colors" />
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-2.5 p-3 rounded-xl bg-slate-50 border border-slate-200 text-[10px] text-slate-500 mt-4">
              <Info className="w-4 h-4 text-indigo-400 shrink-0" />
              <span>
                Selecting an option alters the simulated KPIs shown below. Click options to inspect operational trade-offs.
              </span>
            </div>
          </div>
        </motion.div>
      </div>

      {/* Selected Results */}
      <motion.div 
        variants={itemVariants} 
        className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm border-l-4 border-l-brand-blue"
      >
        <div className="flex items-center justify-between border-b border-slate-100 pb-4 mb-5">
          <h4 className="text-sm font-bold text-slate-900 font-display">
            Simulated Results: <span className="text-brand-blue font-semibold">{getDisplayName(selectedOptionKey)}</span>
          </h4>
          <span className="text-[10px] text-slate-500 font-medium font-sans">
            Based on 51,620 Test Transactions
          </span>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          <div className="flex flex-col gap-1.5">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
              Fraud Capture Rate
            </span>
            <span className="text-2xl font-black text-slate-900 font-display">
              {formatPercent(activeMetrics.fraud_capture_rate)}
            </span>
            <span className="text-[10px] text-slate-500">
              ({activeMetrics.decision_by_true_label.fraud.block + activeMetrics.decision_by_true_label.fraud.review} / {activeMetrics.fraud_count} caught)
            </span>
          </div>

          <div className="flex flex-col gap-1.5">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
              <Search className="w-3.5 h-3.5 text-amber-500 shrink-0" />
              Manual Review Rate
            </span>
            <span className="text-2xl font-black text-slate-900 font-display">
              {formatPercent(activeMetrics.manual_review_rate)}
            </span>
            <span className="text-[10px] text-slate-500">
              ({formatNumber(activeMetrics.decision_counts.review)} items in queue)
            </span>
          </div>

          <div className="flex flex-col gap-1.5">
            <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
              <TrendingUp className="w-3.5 h-3.5 text-brand-blue shrink-0" />
              Review Precision
            </span>
            <span className="text-2xl font-black text-slate-900 font-display">
              {formatPercent(activeMetrics.review_precision)}
            </span>
            <span className="text-[10px] text-slate-500">
              ({formatNumber(activeMetrics.decision_by_true_label.fraud.review)} fraud in reviews)
            </span>
          </div>

          <div className="flex flex-col gap-1.5">
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5 text-red-400 shrink-0" />
              Fraud Miss Rate
            </span>
            <span className="text-2xl font-black text-red-400 font-display">
              {formatPercent(activeMetrics.fraud_miss_rate)}
            </span>
            <span className="text-[10px] text-red-500 font-semibold">
              ({activeMetrics.decision_by_true_label.fraud.allow} slips allowed)
            </span>
          </div>
        </div>
      </motion.div>

      {/* Comparison Chart */}
      <motion.div variants={itemVariants} className="bg-white rounded-2xl p-6 h-[400px] flex flex-col border border-slate-200 shadow-sm">
        <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest mb-6 flex items-center gap-2.5 font-display">
          <span className="h-1.5 w-1.5 rounded-full bg-brand-blue shadow-[0_0_8px_rgba(37,99,235,0.4)]" />
          Pareto Option Comparison Matrix (%)
        </h3>
        <div className="flex-1 min-h-0">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={comparisonChartData} margin={{ top: 10, right: 10, left: 10, bottom: 5 }}>
              <defs>
                <linearGradient id="chartCaptureGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#16A34A" stopOpacity={0.8} />
                  <stop offset="100%" stopColor="#16A34A" stopOpacity={0.15} />
                </linearGradient>
                <linearGradient id="chartPrecisionGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#2563EB" stopOpacity={0.8} />
                  <stop offset="100%" stopColor="#2563EB" stopOpacity={0.15} />
                </linearGradient>
                <linearGradient id="chartRateGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#D97706" stopOpacity={0.8} />
                  <stop offset="100%" stopColor="#D97706" stopOpacity={0.15} />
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
                labelStyle={{ color: '#0F172A', fontWeight: 'bold' }}
                itemStyle={{ fontSize: '11px', color: '#475569' }}
              />
              <Legend 
                iconType="circle"
                iconSize={8}
                wrapperStyle={{ fontSize: '11px', fontFamily: 'Outfit, sans-serif', paddingTop: '10px' }} 
              />
              <Bar dataKey="Fraud Capture" fill="url(#chartCaptureGrad)" stroke="#16A34A" strokeWidth={1} radius={[4, 4, 0, 0]} />
              <Bar dataKey="Review Precision" fill="url(#chartPrecisionGrad)" stroke="#2563EB" strokeWidth={1} radius={[4, 4, 0, 0]} />
              <Bar dataKey="Review Rate" fill="url(#chartRateGrad)" stroke="#D97706" strokeWidth={1} radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </motion.div>
    </motion.div>
  );
};

