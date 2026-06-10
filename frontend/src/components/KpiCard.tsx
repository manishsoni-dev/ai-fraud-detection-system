import React from 'react';
import { motion } from 'framer-motion';
import type { LucideIcon } from 'lucide-react';

interface KpiCardProps {
  title: string;
  value: string | number;
  desc: string;
  icon: LucideIcon;
  progress?: number; // Value in range [0, 1] for progress bar
  color?: string;    // CSS class for color (e.g., bg-emerald-500, text-risk-block)
  iconColor?: string; // CSS class for icon text color
  progressScale?: number; // Scale multiplier for progress visibility
}

export const KpiCard: React.FC<KpiCardProps> = ({
  title,
  value,
  desc,
  icon: Icon,
  progress,
  color = 'bg-brand-blue',
  iconColor = 'text-brand-blue',
  progressScale = 1
}) => {
  const itemVariants = {
    hidden: { opacity: 0, y: 15 },
    show: { opacity: 1, y: 0, transition: { duration: 0.3 } }
  };

  // Determine trend strip styling based on the progress color
  const getTrendStripClass = () => {
    if (color.includes('emerald')) return 'trend-strip-up';
    if (color.includes('red')) return 'trend-strip-down';
    if (color.includes('amber')) return 'border-l-2 border-amber-500 bg-gradient-to-r from-amber-50/50 to-transparent';
    return 'border-l-2 border-brand-blue bg-gradient-to-r from-blue-50/50 to-transparent';
  };

  // If progress is supplied, render accuracy/workload style
  if (progress !== undefined) {
    const percentage = Math.min((progress * progressScale) * 100, 100);
    
    return (
      <motion.div
        variants={itemVariants}
        className={`glass-card-premium rounded-2xl p-6 flex flex-col justify-between overflow-hidden ${getTrendStripClass()}`}
      >
        <div className="relative z-10">
          <div className="flex items-center justify-between mb-4">
            <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
              {title}
            </span>
            <div className={`p-2 rounded-lg bg-slate-50 border border-slate-200 ${iconColor}`}>
              <Icon className="w-4.5 h-4.5" />
            </div>
          </div>
          <div className="text-3xl font-extrabold text-slate-900 tracking-tight font-display mb-3">
            {value}
          </div>
        </div>
        <div className="relative z-10 mt-auto">
          {/* Progress bar container */}
          <div className="w-full bg-slate-100 rounded-full h-1.5 mb-2.5 overflow-hidden border border-slate-200 p-[1px]">
            <motion.div 
              className={`${color} h-full rounded-full shadow-sm`}
              initial={{ width: 0 }}
              animate={{ width: `${percentage}%` }}
              transition={{ duration: 0.8, ease: 'easeOut' }}
            />
          </div>
          <div className="text-[10px] text-slate-500 font-medium">
            {desc}
          </div>
        </div>
      </motion.div>
    );
  }

  // Otherwise, render core volume style (Icon on the right)
  return (
    <motion.div
      variants={itemVariants}
      className="glass-card-premium rounded-2xl p-6 flex items-center justify-between overflow-hidden border-l-2 border-brand-blue/40 bg-gradient-to-r from-blue-50/50 to-transparent"
    >
      <div className="relative z-10 min-w-0 flex-1">
        <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block mb-1">
          {title}
        </span>
        <span className="text-3xl font-extrabold text-slate-900 tracking-tight font-display block mb-1.5 truncate">
          {value}
        </span>
        <span className="text-[10px] text-slate-500 font-medium block truncate">
          {desc}
        </span>
      </div>
      <div className={`p-3.5 rounded-xl bg-slate-50 border border-slate-200 shrink-0 shadow-sm ${iconColor} relative z-10`}>
        <Icon className="w-5.5 h-5.5" />
      </div>
    </motion.div>
  );
};

