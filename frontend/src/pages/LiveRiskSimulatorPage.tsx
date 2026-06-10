import React from 'react';
import { motion } from 'framer-motion';
import { LiveRiskSimulator } from '../components/LiveRiskSimulator';

export const LiveRiskSimulatorPage: React.FC = () => {
  const containerVariants = {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { staggerChildren: 0.05 } }
  };

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="show"
      className="flex flex-col gap-6"
    >
      <div>
        <h2 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-1.5 font-display flex items-center gap-2.5">
          <span className="h-1.5 w-1.5 rounded-full bg-indigo-500 shadow-[0_0_8px_#818cf8]" />
          Live Threat Risk Simulator
        </h2>
        <p className="text-xs text-slate-500 font-light leading-relaxed">
          Simulate a real-time financial transaction to score it against the calibrated business policy.
        </p>
      </div>

      <LiveRiskSimulator />
    </motion.div>
  );
};
