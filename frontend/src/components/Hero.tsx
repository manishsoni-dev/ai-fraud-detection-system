import React from 'react';
import { motion } from 'framer-motion';
import { Shield, Cpu, Activity, Database } from 'lucide-react';

export const Hero: React.FC = () => {
  const statusBadges = [
    { label: 'ML Engine Online', status: 'active' as const, icon: Cpu },
    { label: 'Policy Calibrated', status: 'active' as const, icon: Shield },
    { label: 'Rule Diagnostics', status: 'active' as const, icon: Database },
    { label: 'Error Logs Audited', status: 'active' as const, icon: Activity },
  ];

  return (
    <motion.div 
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6 }}
      className="animated-gradient-border-wrapper mb-8"
    >
      <div className="bg-white px-8 py-7 rounded-[19px] flex flex-col lg:flex-row justify-between items-start lg:items-center gap-6 relative overflow-hidden shadow-glass border border-fintech-border">
        {/* Abstract background circuitry details */}
        <div className="absolute right-0 top-0 w-1/3 h-full opacity-20 pointer-events-none">
          <svg className="w-full h-full text-slate-200" viewBox="0 0 100 100" fill="none">
            <path d="M10 20 H50 L60 30 V70 L80 90" stroke="currentColor" strokeWidth="0.5" strokeDasharray="2 2" />
            <path d="M30 40 H70 L80 50 V80" stroke="currentColor" strokeWidth="0.5" />
            <circle cx="50" cy="20" r="1.5" fill="currentColor" />
            <circle cx="60" cy="30" r="1.5" fill="currentColor" />
            <circle cx="80" cy="90" r="2" fill="currentColor" />
          </svg>
        </div>

        <div className="max-w-3xl flex items-start gap-5 relative z-10">
          <div className="hidden sm:flex p-3 rounded-2xl bg-brand-blue/10 border border-brand-blue/20 text-brand-blue shrink-0 shadow-sm">
            <Shield className="w-8 h-8" />
          </div>
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="h-[2px] w-6 bg-brand-blue" />
              <span className="text-[10px] font-bold text-brand-blue uppercase tracking-widest font-sans">
                Operational Command Center
              </span>
            </div>
            <h1 className="text-3xl font-extrabold tracking-tight mb-2 font-display bg-clip-text text-transparent bg-gradient-to-r from-slate-900 via-slate-800 to-slate-700">
              AI Fraud Risk Engine
            </h1>
            <p className="text-slate-500 text-sm leading-relaxed font-sans font-medium">
              Machine learning transaction classification system with automated threshold calibration, active policy control bounds, and heuristic rule diagnostics. Built for real-time risk decisioning.
            </p>
          </div>
        </div>

        {/* Status badges container */}
        <div className="flex flex-wrap gap-2 md:justify-end shrink-0 max-w-md relative z-10">
          {statusBadges.map((badge, idx) => {
            const Icon = badge.icon;
            return (
              <div key={idx} className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-50 border border-emerald-200 text-[11px] font-medium text-emerald-700 shadow-sm">
                <span className="relative flex h-1.5 w-1.5 shrink-0">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 bg-emerald-400"></span>
                  <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-emerald-500"></span>
                </span>
                <Icon className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                <span>{badge.label}</span>
              </div>
            );
          })}
        </div>
      </div>
    </motion.div>
  );
};


