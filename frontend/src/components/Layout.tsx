import React from 'react';
import { Sidebar } from './Sidebar';
import { AlertCircle } from 'lucide-react';

interface LayoutProps {
  children: React.ReactNode;
  activeSection: string;
  setActiveSection: (section: string) => void;
  apiConnected: boolean | null;
  isDemoMode: boolean;
}

export const Layout: React.FC<LayoutProps> = ({
  children,
  activeSection,
  setActiveSection,
  apiConnected,
  isDemoMode,
}) => {
  return (
    <div className="flex w-screen h-screen overflow-hidden bg-fintech-bg font-sans text-slate-900">
      {/* Sidebar navigation */}
      <Sidebar 
        activeSection={activeSection} 
        setActiveSection={setActiveSection} 
        apiConnected={apiConnected} 
      />

      {/* Main command center panel */}
      <div className="flex-1 flex flex-col h-screen overflow-hidden">
        
        {/* Fallback Warning Header Banner */}
        {isDemoMode && (
          <div className="bg-gradient-to-r from-amber-500/5 via-amber-500/15 to-amber-500/5 border-b border-amber-500/20 px-6 py-2.5 flex items-center justify-center gap-2 text-xs font-semibold text-amber-400 z-40 select-none shadow-[0_2px_15px_rgba(245,158,11,0.05)]">
            <AlertCircle className="w-4 h-4 shrink-0 text-amber-500 animate-pulse" />
            <span>Operating in Offline Demo Mode. Start the FastAPI backend to query production rule engines in real-time.</span>
          </div>
        )}

        {/* Scrollable command canvas */}
        <main className="flex-1 overflow-y-auto relative px-8 py-8 pb-20">
          {/* Subtle light mode ambient gradients */}
          <div className="absolute top-[-10%] right-[-10%] w-[600px] h-[600px] bg-brand-blue/5 rounded-full filter blur-[150px] pointer-events-none z-0" />
          <div className="absolute bottom-[-10%] left-[-5%] w-[500px] h-[500px] bg-emerald-500/5 rounded-full filter blur-[130px] pointer-events-none z-0" />

          <div className="relative z-10 max-w-7xl mx-auto flex flex-col gap-6">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
};

