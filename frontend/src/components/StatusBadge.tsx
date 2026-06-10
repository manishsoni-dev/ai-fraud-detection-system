import React from 'react';

interface StatusBadgeProps {
  label: string;
  status: 'active' | 'warning' | 'inactive';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, status }) => {
  const getStatusColor = () => {
    switch (status) {
      case 'active':
        return {
          ping: 'bg-emerald-400',
          dot: 'bg-emerald-500 shadow-glow-allow',
        };
      case 'warning':
        return {
          ping: 'bg-amber-400',
          dot: 'bg-amber-500 shadow-glow-review',
        };
      case 'inactive':
        return {
          ping: 'bg-red-400',
          dot: 'bg-red-500 shadow-glow-block',
        };
    }
  };

  const colors = getStatusColor();

  return (
    <div className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-900/80 border border-fintech-border text-[11px] font-medium text-slate-300 shadow-glass">
      <span className="relative flex h-2 w-2">
        <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${colors.ping}`}></span>
        <span className={`relative inline-flex rounded-full h-2 w-2 ${colors.dot}`}></span>
      </span>
      <span>{label}</span>
    </div>
  );
};
