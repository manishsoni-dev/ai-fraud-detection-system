import React from 'react';
import type { ErrorAnalysis } from '../lib/api';
import { HelpCircle, AlertCircle, Lock, ShieldAlert } from 'lucide-react';

interface ErrorAnalysisPanelProps {
  errorData: ErrorAnalysis;
}

export const ErrorAnalysisPanel: React.FC<ErrorAnalysisPanelProps> = ({ errorData }) => {
  const { missed_fraud_summary, false_block_summary, false_review_summary } = errorData;

  return (
    <div>
      <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-4 font-display flex items-center gap-2.5">
        <HelpCircle className="w-4.5 h-4.5 text-indigo-400" />
        Error Group Diagnostics
      </h3>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        
        {/* Missed Frauds (Escapes) Drilldown */}
        <div className="glass-card-premium rounded-2xl p-5 border-l-2 border-red-500/80 bg-red-950/5 flex flex-col justify-between min-h-[300px]">
          <div>
            <h4 className="text-xs font-bold text-red-400 mb-3 flex items-center gap-2 font-display uppercase tracking-wider">
              <ShieldAlert className="w-4 h-4 text-red-400 shrink-0" />
              Missed Fraud ({missed_fraud_summary.count} Cases)
            </h4>
            <div className="flex flex-col gap-3 text-xs text-slate-400 leading-relaxed font-sans font-light">
              <p>
                Why they missed: The model assigned these an average fraud probability of <span className="text-white font-semibold">{(missed_fraud_summary.average_fraud_probability * 100).toFixed(1)}%</span> (below 55% prediction threshold) and the rules only scored them at <span className="text-white font-semibold">{(missed_fraud_summary.average_rule_risk_score * 100).toFixed(1)}%</span>.
              </p>
              
              <div className="h-[1px] bg-white/[0.04]" />
              
              <div>
                <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider block mb-1.5 font-display">Common Tx Types</span>
                <div className="flex flex-col gap-1">
                  {Object.entries(missed_fraud_summary.common_transaction_types).map(([type, count]) => (
                    <div key={type} className="flex justify-between font-mono text-[10px] text-slate-300">
                      <span>{type}</span>
                      <span className="font-bold text-slate-400">{count} cases</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="h-[1px] bg-white/[0.04]" />

              <div>
                <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider block mb-1.5 font-display">Top Triggered Flags</span>
                <ul className="list-disc list-inside text-[10px] text-slate-300 flex flex-col gap-0.5 font-mono">
                  {Object.entries(missed_fraud_summary.common_rule_flags).slice(0, 3).map(([flag, count]) => (
                    <li key={flag} className="truncate">{flag} ({count})</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>

        {/* False Blocks Drilldown */}
        <div className="glass-card-premium rounded-2xl p-5 border-l-2 border-slate-500/60 bg-gradient-to-r from-slate-500/5 to-transparent flex flex-col justify-between min-h-[300px]">
          <div>
            <h4 className="text-xs font-bold text-slate-300 mb-3 flex items-center gap-2 font-display uppercase tracking-wider">
              <Lock className="w-4 h-4 text-slate-400 shrink-0" />
              False Blocks ({false_block_summary.count} Cases)
            </h4>
            <div className="flex flex-col gap-3 text-xs text-slate-400 leading-relaxed font-sans font-light">
              <p>
                Why they blocked: The machine learning model falsely evaluated these clean transactions as highly suspicious with a massive <span className="text-white font-semibold">{(false_block_summary.average_fraud_probability * 100).toFixed(1)}%</span> average fraud probability.
              </p>

              <div className="h-[1px] bg-white/[0.04]" />

              <div>
                <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider block mb-1.5 font-display">Common Tx Types</span>
                <div className="flex flex-col gap-1">
                  {Object.entries(false_block_summary.common_transaction_types).map(([type, count]) => (
                    <div key={type} className="flex justify-between font-mono text-[10px] text-slate-300">
                      <span>{type}</span>
                      <span className="font-bold text-slate-400">{count} cases</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="h-[1px] bg-white/[0.04]" />

              <div>
                <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider block mb-1.5 font-display">Top Triggered Flags</span>
                <ul className="list-disc list-inside text-[10px] text-slate-300 flex flex-col gap-0.5 font-mono">
                  {Object.entries(false_block_summary.common_rule_flags).slice(0, 3).map(([flag, count]) => (
                    <li key={flag} className="truncate">{flag} ({count})</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>

        {/* False Reviews Drilldown */}
        <div className="glass-card-premium rounded-2xl p-5 border-l-2 border-amber-500/80 bg-amber-950/5 flex flex-col justify-between min-h-[300px]">
          <div>
            <h4 className="text-xs font-bold text-amber-400 mb-3 flex items-center gap-2 font-display uppercase tracking-wider">
              <AlertCircle className="w-4 h-4 text-amber-400 shrink-0" />
              False Reviews ({false_review_summary.count} Cases)
            </h4>
            <div className="flex flex-col gap-3 text-xs text-slate-400 leading-relaxed font-sans font-light">
              <p>
                Why they reviewed: The ML model assigned an elevated average probability of <span className="text-white font-semibold">{(false_review_summary.average_fraud_probability * 100).toFixed(1)}%</span>, combined with a rule risk score averaging <span className="text-white font-semibold">{(false_review_summary.average_rule_risk_score * 100).toFixed(1)}%</span>.
              </p>

              <div className="h-[1px] bg-white/[0.04]" />

              <div>
                <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider block mb-1.5 font-display">Common Tx Types</span>
                <div className="flex flex-col gap-1">
                  {Object.entries(false_review_summary.common_transaction_types).map(([type, count]) => (
                    <div key={type} className="flex justify-between font-mono text-[10px] text-slate-300">
                      <span>{type}</span>
                      <span className="font-bold text-slate-400">{count} cases</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="h-[1px] bg-white/[0.04]" />

              <div>
                <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider block mb-1.5 font-display">Top Triggered Flags</span>
                <ul className="list-disc list-inside text-[10px] text-slate-300 flex flex-col gap-0.5 font-mono">
                  {Object.entries(false_review_summary.common_rule_flags).slice(0, 3).map(([flag, count]) => (
                    <li key={flag} className="truncate">{flag} ({count})</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
};

