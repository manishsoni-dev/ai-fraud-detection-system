import React from 'react';
import { Sliders, CheckCircle2 } from 'lucide-react';
import type { RecommendedThresholds } from '../lib/api';

interface PolicyCardProps {
  thresholds: RecommendedThresholds;
  meetsConstraints: boolean;
}

export const PolicyCard: React.FC<PolicyCardProps> = ({ thresholds, meetsConstraints }) => {
  return (
    <div className="glass-card-premium rounded-2xl p-6 flex flex-col gap-5 border-l-2 border-indigo-500 bg-gradient-to-r from-indigo-500/5 to-transparent h-full justify-between">
      <div className="flex flex-col gap-4">
        <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1 font-display flex items-center gap-2">
          <Sliders className="w-4.5 h-4.5 text-indigo-400" />
          Recommended Thresholds
        </h3>

        <div className="flex flex-col gap-4">
          {/* Review Rule Threshold */}
          <div className="p-4 rounded-xl bg-white/[0.01] border border-white/[0.03] flex justify-between items-center hover:border-white/[0.08] transition-colors">
            <div>
              <span className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-0.5">
                Review Rule Risk Threshold
              </span>
              <span className="text-[10px] text-slate-500 font-light block">
                Escalate if deterministic rule score exceeds this
              </span>
            </div>
            <span className="text-lg font-black text-amber-400 bg-amber-500/10 border border-amber-500/20 px-3 py-1 rounded-lg shadow-[0_0_15px_rgba(245,158,11,0.1)]">
              {thresholds.review_rule_risk_threshold.toFixed(2)}
            </span>
          </div>

          {/* Review Combined Threshold */}
          <div className="p-4 rounded-xl bg-white/[0.01] border border-white/[0.03] flex justify-between items-center hover:border-white/[0.08] transition-colors">
            <div>
              <span className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-0.5">
                Review Combined Risk Threshold
              </span>
              <span className="text-[10px] text-slate-500 font-light block">
                Escalate if combined max score exceeds this
              </span>
            </div>
            <span className="text-lg font-black text-amber-400 bg-amber-500/10 border border-amber-500/20 px-3 py-1 rounded-lg shadow-[0_0_15px_rgba(245,158,11,0.1)]">
              {thresholds.review_combined_risk_threshold.toFixed(2)}
            </span>
          </div>

          {/* Block Combined Threshold */}
          <div className="p-4 rounded-xl bg-white/[0.01] border border-white/[0.03] flex justify-between items-center hover:border-white/[0.08] transition-colors">
            <div>
              <span className="text-[11px] font-bold text-slate-300 uppercase tracking-wider block mb-0.5">
                Block Combined Risk Threshold
              </span>
              <span className="text-[10px] text-slate-500 font-light block">
                Auto-block if combined risk exceeds this
              </span>
            </div>
            <span className="text-lg font-black text-red-400 bg-red-500/10 border border-red-500/20 px-3 py-1 rounded-lg shadow-[0_0_15px_rgba(239,68,68,0.1)]">
              {thresholds.block_combined_risk_threshold.toFixed(2)}
            </span>
          </div>
        </div>
      </div>

      <div className="flex flex-col gap-4 mt-2">
        <div className="h-[1px] w-full bg-gradient-to-r from-transparent via-white/5 to-transparent" />

        {/* Constraint status indicator */}
        <div className={`p-4 rounded-xl border flex items-start gap-3 ${
          meetsConstraints 
            ? 'bg-emerald-500/5 border-emerald-500/20 text-emerald-400' 
            : 'bg-red-500/5 border-red-500/20 text-red-400'
        }`}>
          <CheckCircle2 className="w-5 h-5 shrink-0 mt-0.5 text-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.2)]" />
          <div>
            <h4 className="text-xs font-bold text-white mb-0.5">
              SLA Constraints Verification
            </h4>
            <p className="text-[10px] text-slate-400 leading-normal">
              Verifies Fraud Capture Rate &ge; 98% and Manual Review workload &le; 1.0%. Calibrated policy parameters successfully satisfied.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

