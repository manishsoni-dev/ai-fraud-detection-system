import React from 'react';
import { 
  LayoutDashboard, 
  BarChart3, 
  Sliders, 
  FileSpreadsheet, 
  AlertTriangle, 
  Activity, 
  ShieldAlert, 
  CheckCircle2, 
  AlertCircle,
  User,
  ShieldCheck
} from 'lucide-react';
import { motion } from 'framer-motion';

interface SidebarProps {
  activeSection: string;
  setActiveSection: (section: string) => void;
  apiConnected: boolean | null;
}

export const Sidebar: React.FC<SidebarProps> = ({ 
  activeSection, 
  setActiveSection, 
  apiConnected 
}) => {
  const menuItems = [
    { id: 'overview', name: 'Executive Overview', icon: LayoutDashboard },
    { id: 'breakdown', name: 'Decision Breakdown', icon: BarChart3 },
    { id: 'calibration', name: 'Policy Calibration', icon: Sliders },
    { id: 'diagnostics', name: 'Rule Diagnostics', icon: FileSpreadsheet },
    { id: 'errors', name: 'Error Analysis', icon: AlertTriangle },
    { id: 'simulator', name: 'Live Risk Simulator', icon: Activity },
  ];

  return (
    <aside className="w-72 h-screen sticky top-0 flex flex-col justify-between border-r border-fintech-border bg-white px-5 py-6 select-none z-30 overflow-hidden">
      {/* Decorative background grid elements in sidebar */}
      <div className="absolute top-0 left-0 w-full h-[150px] bg-gradient-to-b from-brand-blue/5 to-transparent pointer-events-none" />

      {/* Brand Logo Header */}
      <div className="flex flex-col gap-6 relative z-10">
        <div className="flex items-center gap-3 px-2">
          <div className="relative">
            <div className="p-2.5 rounded-xl bg-gradient-to-tr from-indigo-500 via-purple-600 to-pink-500 shadow-[0_0_20px_rgba(99,102,241,0.3)] border border-white/10">
              <ShieldAlert className="w-5 h-5 text-white" />
            </div>
            <div className="absolute -top-1 -right-1 w-3 h-3 bg-emerald-500 rounded-full border-2 border-[#03060f] flex items-center justify-center">
              <span className="w-1 h-1 bg-white rounded-full animate-ping" />
            </div>
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <h1 className="text-lg font-extrabold tracking-tight font-display bg-clip-text text-transparent bg-gradient-to-r from-slate-900 to-slate-700">
                RiskCommand
              </h1>
              <span className="px-1.5 py-0.5 rounded text-[8px] bg-brand-blue/10 border border-brand-blue/20 text-brand-blue font-bold uppercase tracking-wider">
                ML v2
              </span>
            </div>
            <p className="text-[10px] text-slate-500 font-semibold tracking-wide">
              FRAUD DETECTION HUB
            </p>
          </div>
        </div>

        <div className="h-[1px] w-full bg-gradient-to-r from-slate-200 via-slate-100 to-transparent" />

        {/* Navigation Menu */}
        <nav className="flex flex-col gap-1">
          {menuItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeSection === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveSection(item.id)}
                className={`relative flex items-center gap-3.5 px-4 py-3 rounded-xl text-sm font-medium transition-colors duration-200 group ${
                  isActive 
                    ? 'text-slate-900' 
                    : 'text-slate-500 hover:text-slate-900 hover:bg-slate-50'
                }`}
              >
                {/* Framer motion background for high fidelity active transition */}
                {isActive && (
                  <motion.div
                    layoutId="activeNavBg"
                    className="absolute inset-0 bg-brand-blue/10 rounded-xl border border-brand-blue/20"
                    transition={{ type: 'spring', stiffness: 380, damping: 30 }}
                  />
                )}
                {isActive && (
                  <div className="active-nav-indicator" />
                )}

                <Icon className={`relative z-10 w-4.5 h-4.5 transition-transform duration-200 ${
                  isActive ? 'text-brand-blue scale-105' : 'text-slate-400 group-hover:scale-105 group-hover:text-brand-blue'
                }`} />
                <span className="relative z-10">{item.name}</span>
                
                {isActive && (
                  <span className="relative z-10 ml-auto w-1 h-1 rounded-full bg-brand-blue shadow-[0_0_8px_rgba(37,99,235,0.5)]" />
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer Area with Risk Administrator Profile & System Status */}
      <div className="flex flex-col gap-4 relative z-10">
        <div className="h-[1px] w-full bg-gradient-to-r from-transparent via-slate-200 to-transparent" />

        {/* User Card */}
        <div className="flex items-center gap-3 px-2.5 py-2 rounded-xl bg-slate-50 border border-slate-200">
          <div className="relative">
            <div className="w-8 h-8 rounded-lg bg-brand-blue/10 border border-brand-blue/20 flex items-center justify-center">
              <User className="w-4 h-4 text-brand-blue" />
            </div>
            <div className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 bg-emerald-500 rounded-full border-2 border-white flex items-center justify-center">
              <div className="w-1 h-1 bg-white rounded-full" />
            </div>
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-1">
              <span className="text-xs font-semibold text-slate-900 truncate">Alex Sterling</span>
              <ShieldCheck className="w-3.5 h-3.5 text-brand-blue shrink-0" />
            </div>
            <p className="text-[10px] text-slate-500 font-medium truncate">Risk Admin • Ops Alpha</p>
          </div>
        </div>

        {/* System Connection Badge */}
        <div className="flex items-center justify-between px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 text-xs">
          <div className="flex items-center gap-2">
            {apiConnected ? (
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
            ) : apiConnected === false ? (
              <AlertCircle className="w-3.5 h-3.5 text-amber-500 animate-pulse shrink-0" />
            ) : (
              <div className="w-3.5 h-3.5 rounded-full border-2 border-t-transparent border-indigo-500 animate-spin shrink-0" />
            )}
            <span className="text-slate-400 font-medium text-[11px]">Backend API</span>
          </div>
          <span className={`font-bold uppercase tracking-wider text-[9px] px-1.5 py-0.5 rounded ${
            apiConnected ? 'text-emerald-400 bg-emerald-500/10' : 'text-amber-400 bg-amber-500/10'
          }`}>
            {apiConnected ? 'ONLINE' : 'DEMO MODE'}
          </span>
        </div>

        <p className="text-[9px] text-center text-slate-600 font-medium tracking-wide">
          Confidential • Fraud Ops Command
        </p>
      </div>
    </aside>
  );
};
