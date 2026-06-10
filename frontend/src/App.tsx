import { useState, useEffect } from 'react';
import { Layout } from './components/Layout';
import { Hero } from './components/Hero';
import { ExecutiveOverview } from './pages/ExecutiveOverview';
import { DecisionBreakdown } from './pages/DecisionBreakdown';
import { PolicyCalibration } from './pages/PolicyCalibration';
import { RuleDiagnostics } from './pages/RuleDiagnostics';
import { ErrorAnalysis } from './pages/ErrorAnalysis';
import { LiveRiskSimulatorPage } from './pages/LiveRiskSimulatorPage';
import { 
  getHealth, 
  getPolicyMetrics, 
  getPolicyRecommendation, 
  getRuleDiagnostics, 
  getErrorAnalysis 
} from './lib/api';
import type { 
  PolicyMetrics, 
  PolicyRecommendation, 
  RuleDiagnostics as RuleDiagnosticsType, 
  ErrorAnalysis as ErrorAnalysisType 
} from './lib/api';
import { 
  mockPolicyMetrics, 
  mockPolicyRecommendation, 
  mockRuleDiagnostics, 
  mockErrorAnalysis 
} from './lib/mockData';
import { motion, AnimatePresence } from 'framer-motion';
import { RefreshCw, AlertCircle } from 'lucide-react';

function App() {
  const [activeSection, setActiveSection] = useState<string>('overview');
  const [apiConnected, setApiConnected] = useState<boolean | null>(null);
  const [isDemoMode, setIsDemoMode] = useState<boolean>(false);
  
  // Data States
  const [metrics, setMetrics] = useState<PolicyMetrics | null>(null);
  const [recommendation, setRecommendation] = useState<PolicyRecommendation | null>(null);
  const [ruleDiagnostics, setRuleDiagnostics] = useState<RuleDiagnosticsType | null>(null);
  const [errorAnalysis, setErrorAnalysis] = useState<ErrorAnalysisType | null>(null);
  
  // Loading & Error States
  const [isLoading, setIsLoading] = useState(true);
  const [loadingError, setLoadingError] = useState<string | null>(null);

  useEffect(() => {
    async function initDashboard() {
      setIsLoading(true);
      setLoadingError(null);
      
      try {
        // 1. Probe Health liveness to see if FastAPI is online
        let online = false;
        try {
          const health = await getHealth();
          online = health.status === 'ok';
          setApiConnected(online);
          setIsDemoMode(false);
        } catch (e) {
          // If liveness check fails, trigger demo mode directly
          setApiConnected(false);
          setIsDemoMode(true);
        }

        // 2. Fetch Report Datasets
        if (online) {
          try {
            const [pMetrics, pRec, rDiag, eAnalysis] = await Promise.all([
              getPolicyMetrics(),
              getPolicyRecommendation(),
              getRuleDiagnostics(),
              getErrorAnalysis()
            ]);

            setMetrics(pMetrics);
            setRecommendation(pRec);
            setRuleDiagnostics(rDiag);
            setErrorAnalysis(eAnalysis);
          } catch (fetchErr) {
            console.warn("Fetches failed, falling back to mockData files.", fetchErr);
            setIsDemoMode(true);
            loadMockData();
          }
        } else {
          loadMockData();
        }
      } catch (err: any) {
        console.error("Dashboard initialization fatal error:", err);
        setIsDemoMode(true);
        loadMockData();
      } finally {
        setIsLoading(false);
      }
    }

    function loadMockData() {
      setMetrics(mockPolicyMetrics);
      setRecommendation(mockPolicyRecommendation);
      setRuleDiagnostics(mockRuleDiagnostics);
      setErrorAnalysis(mockErrorAnalysis);
    }

    initDashboard();
  }, []);

  const renderActivePage = () => {
    if (!metrics || !recommendation || !ruleDiagnostics || !errorAnalysis) return null;

    switch (activeSection) {
      case 'overview':
        return <ExecutiveOverview metrics={metrics} />;
      case 'breakdown':
        return <DecisionBreakdown metrics={metrics} />;
      case 'calibration':
        return <PolicyCalibration recommendation={recommendation} />;
      case 'diagnostics':
        return <RuleDiagnostics diagnostics={ruleDiagnostics} />;
      case 'errors':
        return <ErrorAnalysis errorData={errorAnalysis} />;
      case 'simulator':
        return <LiveRiskSimulatorPage />;
      default:
        return <ExecutiveOverview metrics={metrics} />;
    }
  };

  return (
    <Layout 
      activeSection={activeSection} 
      setActiveSection={setActiveSection} 
      apiConnected={apiConnected} 
      isDemoMode={isDemoMode}
    >
      <Hero />

      <div className="flex-1">
        <AnimatePresence mode="wait">
          {isLoading ? (
            <motion.div
              key="loading"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="flex flex-col justify-center items-center h-[450px] gap-4"
            >
              <RefreshCw className="w-8 h-8 text-brand-purple animate-spin" />
              <span className="text-xs text-slate-500 font-semibold uppercase tracking-wider">
                Assembling Risk Command Center...
              </span>
            </motion.div>
          ) : loadingError ? (
            <motion.div
              key="error"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="flex flex-col justify-center items-center h-[450px] gap-4 text-center"
            >
              <AlertCircle className="w-10 h-10 text-red-500" />
              <div>
                <h3 className="text-sm font-bold text-white mb-1">Boot Failure</h3>
                <p className="text-xs text-slate-400 font-light max-w-sm">
                  Failed to fetch or compile core fraud report artifacts: {loadingError}
                </p>
              </div>
            </motion.div>
          ) : (
            <motion.div
              key={activeSection}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.25, ease: 'easeInOut' }}
            >
              {renderActivePage()}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </Layout>
  );
}

export default App;
