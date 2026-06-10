import React from 'react';
import { FileSpreadsheet, TrendingDown, Info, ShieldCheck } from 'lucide-react';
import type { RuleDiagnostics } from '../lib/api';
import { formatNumber, formatPercent } from '../lib/format';

interface RuleDiagnosticsPanelProps {
  diagnostics: RuleDiagnostics;
}

export const RuleDiagnosticsPanel: React.FC<RuleDiagnosticsPanelProps> = ({ diagnostics }) => {
  const { rule_flag_precision } = diagnostics;

  const ruleFlagsTable = Object.entries(rule_flag_precision)
    .map(([flag, stats]) => ({
      name: flag,
      displayName: flag.replace(/_/g, ' '),
      total: stats.total_flagged,
      fraud: stats.fraud_flagged,
      legit: stats.legitimate_flagged,
      precision: stats.precision,
    }))
    .sort((a, b) => b.precision - a.precision);

  return (
    <div className="glass-card-premium rounded-2xl p-6 border-l-2 border-indigo-500 bg-gradient-to-r from-indigo-500/5 to-transparent">
      <div className="flex items-center justify-between mb-5">
        <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest font-display flex items-center gap-2">
          <FileSpreadsheet className="w-4.5 h-4.5 text-indigo-400" />
          Rule Flag Precision Analytics
        </h3>
        <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider bg-white/[0.02] border border-white/[0.04] px-2 py-0.5 rounded">
          Sorted by Signal Fidelity
        </span>
      </div>
      
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="border-b border-white/[0.04] text-slate-400 font-bold uppercase tracking-wider text-[10px]">
              <th className="py-3 px-4">Rule Code Key</th>
              <th className="py-3 px-4">Fidelity Status</th>
              <th className="py-3 px-4">Total Flagged</th>
              <th className="py-3 px-4 text-emerald-400">Fraud Flagged</th>
              <th className="py-3 px-4 text-slate-400">Legit Flagged</th>
              <th className="py-3 px-4 text-right text-indigo-400">Fraud Precision</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/[0.02] text-slate-300">
            {ruleFlagsTable.map((rule) => {
              const isHighFidelity = rule.precision >= 0.8;
              const isMediumFidelity = rule.precision >= 0.1 && rule.precision < 0.8;
              return (
                <tr key={rule.name} className="hover:bg-white/[0.01] transition-colors duration-200">
                  <td className="py-3.5 px-4 font-mono font-bold text-slate-200">
                    {rule.name}
                  </td>
                  <td className="py-3.5 px-4">
                    {isHighFidelity ? (
                      <span className="px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 flex items-center gap-1.5 w-max shadow-[0_0_8px_rgba(16,185,129,0.1)]">
                        <ShieldCheck className="w-3.5 h-3.5" />
                        High Fidelity
                      </span>
                    ) : isMediumFidelity ? (
                      <span className="px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 flex items-center gap-1.5 w-max">
                        <Info className="w-3.5 h-3.5" />
                        Medium Fidelity
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-amber-500/10 border border-amber-500/20 text-amber-400 flex items-center gap-1.5 w-max">
                        <TrendingDown className="w-3.5 h-3.5" />
                        Broad Noise
                      </span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 font-medium">{formatNumber(rule.total)}</td>
                  <td className="py-3.5 px-4 text-slate-100 font-medium">{formatNumber(rule.fraud)}</td>
                  <td className="py-3.5 px-4 text-slate-400 font-medium">{formatNumber(rule.legit)}</td>
                  <td className="py-3.5 px-4 text-right font-black text-white">
                    {formatPercent(rule.precision)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

