import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Activity, 
  Play, 
  RefreshCw, 
  ShieldCheck, 
  ShieldAlert, 
  AlertCircle,
  HelpCircle,
  Check,
  CreditCard,
  Sliders,
  DollarSign,
  Barcode
} from 'lucide-react';
import type { TransactionInput, PredictionResponse } from '../lib/api';
import { predictTransaction, simulateLocalPrediction } from '../lib/api';

export const LiveRiskSimulator: React.FC = () => {
  const presets = {
    suspicious_transfer: {
      amount: 500000.0,
      oldbalanceOrg: 500000.0,
      newbalanceOrig: 0.0,
      oldbalanceDest: 0.0,
      newbalanceDest: 0.0,
      step: 12,
      type: 'TRANSFER',
      isFlaggedFraud: 0,
      name: 'Suspicious Transfer Drain',
      desc: 'Full balance sweep to unknown receiver.'
    },
    legit_payment: {
      amount: 125.50,
      oldbalanceOrg: 10000.0,
      newbalanceOrig: 9874.50,
      oldbalanceDest: 500.0,
      newbalanceDest: 625.50,
      step: 24,
      type: 'PAYMENT',
      isFlaggedFraud: 0,
      name: 'Legitimate Payment',
      desc: 'Small amount retail transaction.'
    },
    high_cashout: {
      amount: 200000.0,
      oldbalanceOrg: 250000.0,
      newbalanceOrig: 50000.0,
      oldbalanceDest: 0.0,
      newbalanceDest: 200000.0,
      step: 8,
      type: 'CASH_OUT',
      isFlaggedFraud: 0,
      name: 'High-Value Cash-Out',
      desc: 'Large withdrawal following account setup.'
    },
    source_flagged: {
      amount: 8500.0,
      oldbalanceOrg: 9000.0,
      newbalanceOrig: 500.0,
      oldbalanceDest: 200.0,
      newbalanceDest: 8700.0,
      step: 3,
      type: 'TRANSFER',
      isFlaggedFraud: 1,
      name: 'Source-Flagged Transfer',
      desc: 'Flagged by external AML watchdog filters.'
    }
  };

  const [formData, setFormData] = useState<TransactionInput>({
    amount: 10000,
    oldbalanceOrg: 10000,
    newbalanceOrig: 0,
    oldbalanceDest: 0,
    newbalanceDest: 0,
    step: 1,
    type: 'TRANSFER',
    isFlaggedFraud: 0
  });

  const [isLoading, setIsLoading] = useState(false);
  const [scanStep, setScanStep] = useState('');
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dataSource, setDataSource] = useState<'api' | 'simulated' | null>(null);
  const [activeTab, setActiveTab] = useState<'balances' | 'context'>('balances');

  const handleApplyPreset = (preset: TransactionInput) => {
    setFormData(preset);
    setResult(null);
    setError(null);
    setDataSource(null);
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: name === 'type' ? value : parseFloat(value) || 0
    }));
  };

  const handleRunPrediction = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);
    setResult(null);
    setDataSource(null);

    const steps = [
      'Loading model metadata...', 
      'Running neural fraud network...', 
      'Evaluating business rules...', 
      'Finalizing calibration policy...'
    ];
    for (let i = 0; i < steps.length; i++) {
      setScanStep(steps[i]);
      await new Promise(r => setTimeout(r, 220));
    }

    try {
      const pred = await predictTransaction(formData);
      setResult(pred);
      setDataSource('api');
    } catch (err: any) {
      console.warn("Connection to FastAPI failed, running local V2 rule engine simulation fallback.", err);
      try {
        const localPred = simulateLocalPrediction(formData);
        setResult(localPred);
        setDataSource('simulated');
      } catch (localErr: any) {
        setError('Simulation engine error');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const getDecisionStyles = (dec: 'allow' | 'review' | 'block') => {
    switch (dec) {
      case 'allow': 
        return {
          glow: 'border-emerald-500/50 bg-emerald-50 shadow-sm',
          text: 'text-emerald-700',
          bg: 'bg-emerald-500/20 text-emerald-700 border-emerald-500/30',
          icon: ShieldCheck
        };
      case 'review':
        return {
          glow: 'border-amber-500/50 bg-amber-50 shadow-sm',
          text: 'text-amber-700',
          bg: 'bg-amber-500/20 text-amber-700 border-amber-500/30',
          icon: AlertCircle
        };
      case 'block':
        return {
          glow: 'border-red-500/50 bg-red-50 shadow-sm',
          text: 'text-red-700',
          bg: 'bg-red-500/20 text-red-700 border-red-500/30',
          icon: ShieldAlert
        };
    }
  };

  const getAmountValidation = (amount: number) => {
    if (amount <= 0) return { status: 'bad', text: 'Amount must be > 0' };
    if (amount >= 100000) return { status: 'warning', text: 'High value' };
    return { status: 'good', text: 'Valid amount' };
  };

  const getBalanceValidation = (balance: number) => {
    if (balance < 0) return { status: 'bad', text: 'Cannot be negative' };
    return { status: 'normal', text: '' };
  };

  const getTypeValidation = (type: string) => {
    if (type === 'TRANSFER' || type === 'CASH_OUT') return { status: 'warning', text: 'Higher risk type' };
    if (type === 'PAYMENT') return { status: 'good', text: 'Standard payment' };
    return { status: 'normal', text: '' };
  };

  const getFlaggedValidation = (flag: number) => {
    if (flag === 1) return { status: 'bad', text: 'Flagged by external system' };
    return { status: 'good', text: 'No external flags' };
  };

  const getInputStyles = (status: string) => {
    if (status === 'bad') return 'border-red-500 focus:border-red-600 text-slate-900 bg-white shadow-sm';
    if (status === 'warning') return 'border-amber-500 focus:border-amber-600 text-slate-900 bg-white shadow-sm';
    if (status === 'good') return 'border-emerald-500 focus:border-emerald-600 text-slate-900 bg-white shadow-sm';
    return 'border-slate-300 focus:border-brand-blue text-slate-900 bg-white shadow-sm';
  };

  const getHelperStyles = (status: string) => {
    if (status === 'bad') return 'text-red-600';
    if (status === 'warning') return 'text-amber-600';
    if (status === 'good') return 'text-emerald-600';
    return 'text-transparent hidden';
  };

  const getReasonColor = (reason: string) => {
    const r = reason.toLowerCase();
    if (r.includes('exceeds') || r.includes('high') || r.includes('flagged') || r.includes('drain')) return 'text-red-600';
    if (r.includes('safe') || r.includes('normal') || r.includes('low')) return 'text-emerald-600';
    return 'text-slate-600';
  };

  const mockRefId = React.useMemo(() => {
    return `TX-${(Math.random() * 1000000 | 0).toString(16).toUpperCase()}-V2`;
  }, [result]);

  return (
    <div className="flex flex-col gap-6">
      
      {/* Preset Buttons */}
      <div className="flex flex-col gap-3">
        <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest flex items-center gap-2">
          <Activity className="w-4 h-4 text-brand-blue" />
          Choose Threat Preset Loadout
        </h3>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {Object.entries(presets).map(([key, item]) => (
            <button
              key={key}
              type="button"
              onClick={() => handleApplyPreset({
                amount: item.amount,
                oldbalanceOrg: item.oldbalanceOrg,
                newbalanceOrig: item.newbalanceOrig,
                oldbalanceDest: item.oldbalanceDest,
                newbalanceDest: item.newbalanceDest,
                step: item.step,
                type: item.type,
                isFlaggedFraud: item.isFlaggedFraud
              })}
              className="bg-white p-4 rounded-xl text-left border border-slate-200 transition-all hover:border-brand-blue/40 hover:shadow-md flex flex-col justify-between group cursor-pointer"
            >
              <div>
                <span className="text-xs font-bold text-slate-900 block mb-0.5 group-hover:text-brand-blue transition-colors">{item.name}</span>
                <span className="text-[10px] text-slate-500 font-medium block leading-relaxed line-clamp-2">{item.desc}</span>
              </div>
              <span className="text-[9px] font-bold text-brand-blue group-hover:text-blue-700 uppercase tracking-widest mt-4 flex items-center gap-1.5 transition-colors">
                Load Preset <Play className="w-2.5 h-2.5 fill-current" />
              </span>
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        
        {/* Left Form */}
        <div className="lg:col-span-6 bg-white rounded-2xl p-6 border border-slate-200 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex justify-between items-center mb-5 border-b border-slate-100 pb-2">
              <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest font-display">
                Transaction Input Vector
              </h3>
              <span className="text-[10px] text-slate-400 font-bold font-mono">CALIBRATION PROTOCOL</span>
            </div>

            {/* Tab Navigation */}
            <div className="flex border-b border-slate-200 mb-5 p-[2px] bg-slate-100 rounded-xl">
              <button
                type="button"
                onClick={() => setActiveTab('balances')}
                className={`flex-1 py-2 rounded-lg text-[10px] font-bold uppercase tracking-wider transition-all cursor-pointer ${
                  activeTab === 'balances'
                    ? 'bg-white text-brand-blue border border-slate-200 shadow-sm'
                    : 'text-slate-500 hover:text-slate-700 border border-transparent'
                }`}
              >
                Amounts & Balances
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('context')}
                className={`flex-1 py-2 rounded-lg text-[10px] font-bold uppercase tracking-wider transition-all cursor-pointer ${
                  activeTab === 'context'
                    ? 'bg-white text-brand-blue border border-slate-200 shadow-sm'
                    : 'text-slate-500 hover:text-slate-700 border border-transparent'
                }`}
              >
                Metadata & AML Flags
              </button>
            </div>

            <form onSubmit={handleRunPrediction} className="flex flex-col gap-4">
              {activeTab === 'balances' && (
                <motion.div
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="flex flex-col gap-4"
                >
                  <div className="flex flex-col gap-1.5">
                    <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
                      <DollarSign className="w-3.5 h-3.5 text-brand-blue" />
                      Transaction Amount ($)
                    </label>
                    <input
                      type="number"
                      name="amount"
                      value={formData.amount}
                      onChange={handleInputChange}
                      step="0.01"
                      className={`border rounded-xl px-4 py-2.5 text-xs focus:outline-none font-mono transition-colors ${getInputStyles(getAmountValidation(formData.amount).status)}`}
                    />
                    <span className={`text-[10px] font-medium mt-0.5 ${getHelperStyles(getAmountValidation(formData.amount).status)}`}>
                      {getAmountValidation(formData.amount).text}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="flex flex-col gap-1.5">
                      <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
                        Sender Bal (Before)
                      </label>
                      <input
                        type="number"
                        name="oldbalanceOrg"
                        value={formData.oldbalanceOrg}
                        onChange={handleInputChange}
                        step="0.01"
                        className={`border rounded-xl px-4 py-2.5 text-xs focus:outline-none font-mono transition-colors ${getInputStyles(getBalanceValidation(formData.oldbalanceOrg).status)}`}
                      />
                      <span className={`text-[10px] font-medium mt-0.5 ${getHelperStyles(getBalanceValidation(formData.oldbalanceOrg).status)}`}>
                        {getBalanceValidation(formData.oldbalanceOrg).text}
                      </span>
                    </div>

                    <div className="flex flex-col gap-1.5">
                      <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
                        Sender Bal (After)
                      </label>
                      <input
                        type="number"
                        name="newbalanceOrig"
                        value={formData.newbalanceOrig}
                        onChange={handleInputChange}
                        step="0.01"
                        className={`border rounded-xl px-4 py-2.5 text-xs focus:outline-none font-mono transition-colors ${getInputStyles(getBalanceValidation(formData.newbalanceOrig).status)}`}
                      />
                      <span className={`text-[10px] font-medium mt-0.5 ${getHelperStyles(getBalanceValidation(formData.newbalanceOrig).status)}`}>
                        {getBalanceValidation(formData.newbalanceOrig).text}
                      </span>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="flex flex-col gap-1.5">
                      <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
                        Recipient Bal (Before)
                      </label>
                      <input
                        type="number"
                        name="oldbalanceDest"
                        value={formData.oldbalanceDest}
                        onChange={handleInputChange}
                        step="0.01"
                        className={`border rounded-xl px-4 py-2.5 text-xs focus:outline-none font-mono transition-colors ${getInputStyles(getBalanceValidation(formData.oldbalanceDest).status)}`}
                      />
                      <span className={`text-[10px] font-medium mt-0.5 ${getHelperStyles(getBalanceValidation(formData.oldbalanceDest).status)}`}>
                        {getBalanceValidation(formData.oldbalanceDest).text}
                      </span>
                    </div>

                    <div className="flex flex-col gap-1.5">
                      <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
                        Recipient Bal (After)
                      </label>
                      <input
                        type="number"
                        name="newbalanceDest"
                        value={formData.newbalanceDest}
                        onChange={handleInputChange}
                        step="0.01"
                        className={`border rounded-xl px-4 py-2.5 text-xs focus:outline-none font-mono transition-colors ${getInputStyles(getBalanceValidation(formData.newbalanceDest).status)}`}
                      />
                      <span className={`text-[10px] font-medium mt-0.5 ${getHelperStyles(getBalanceValidation(formData.newbalanceDest).status)}`}>
                        {getBalanceValidation(formData.newbalanceDest).text}
                      </span>
                    </div>
                  </div>
                </motion.div>
              )}

              {activeTab === 'context' && (
                <motion.div
                  initial={{ opacity: 0, x: 10 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="flex flex-col gap-4"
                >
                  <div className="grid grid-cols-2 gap-4">
                    <div className="flex flex-col gap-1.5">
                      <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
                        <CreditCard className="w-3.5 h-3.5 text-brand-blue" />
                        Tx Type
                      </label>
                      <select
                        name="type"
                        value={formData.type}
                        onChange={handleInputChange}
                        className={`border rounded-xl px-4 py-2.5 text-xs focus:outline-none transition-colors ${getInputStyles(getTypeValidation(formData.type).status)}`}
                      >
                        <option value="PAYMENT">PAYMENT</option>
                        <option value="TRANSFER">TRANSFER</option>
                        <option value="CASH_OUT">CASH_OUT</option>
                        <option value="CASH_IN">CASH_IN</option>
                        <option value="DEBIT">DEBIT</option>
                      </select>
                      <span className={`text-[10px] font-medium mt-0.5 ${getHelperStyles(getTypeValidation(formData.type).status)}`}>
                        {getTypeValidation(formData.type).text}
                      </span>
                    </div>

                    <div className="flex flex-col gap-1.5">
                      <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
                        <Sliders className="w-3.5 h-3.5 text-brand-blue" />
                        Simulation Hour
                      </label>
                      <input
                        type="number"
                        name="step"
                        value={formData.step}
                        onChange={handleInputChange}
                        min="0"
                        className="bg-white border border-slate-300 focus:border-brand-blue rounded-xl px-4 py-2.5 text-xs text-slate-900 focus:outline-none font-mono transition-colors shadow-sm"
                      />
                    </div>
                  </div>

                  <div className="flex flex-col gap-1.5">
                    <label className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
                      Source Flag System (AML Alert)
                    </label>
                    <select
                      name="isFlaggedFraud"
                      value={formData.isFlaggedFraud}
                      onChange={handleInputChange}
                      className={`border rounded-xl px-4 py-2.5 text-xs focus:outline-none transition-colors ${getInputStyles(getFlaggedValidation(formData.isFlaggedFraud).status)}`}
                    >
                      <option value={0}>Normal Flow (Unflagged)</option>
                      <option value={1}>Rule Alert (Flagged by source database)</option>
                    </select>
                    <span className={`text-[10px] font-medium mt-0.5 ${getHelperStyles(getFlaggedValidation(formData.isFlaggedFraud).status)}`}>
                      {getFlaggedValidation(formData.isFlaggedFraud).text}
                    </span>
                  </div>
                </motion.div>
              )}

              <button
                type="submit"
                disabled={isLoading}
                className="mt-6 w-full bg-brand-blue hover:bg-blue-700 disabled:opacity-50 text-white font-bold py-3.5 px-4 rounded-xl text-xs tracking-wider uppercase flex items-center justify-center gap-2 shadow-sm transition-all cursor-pointer"
              >
                {isLoading ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    Analyzing Risk Profile...
                  </>
                ) : (
                  <>
                    <Play className="w-4 h-4" />
                    Score Risk Profile
                  </>
                )}
              </button>
            </form>
          </div>
        </div>

        {/* Right Output */}
        <div className="lg:col-span-6 h-full flex flex-col">
          <AnimatePresence mode="wait">
            
            {isLoading && (
              <motion.div
                key="loading"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                className="bg-white border border-slate-200 rounded-2xl p-6 h-full flex flex-col justify-center items-center text-center gap-6 min-h-[440px] relative overflow-hidden shadow-sm"
              >
                {/* Visual Scan line overlay */}
                <div className="scan-line" />

                <div className="relative flex items-center justify-center h-20 w-20">
                  <div className="absolute h-full w-full rounded-full border-4 border-slate-100 border-t-brand-blue animate-spin" />
                  <div className="absolute h-[80%] w-[80%] rounded-full border-4 border-slate-100 border-b-purple-500 animate-spin" style={{ animationDirection: 'reverse' }} />
                  <Activity className="w-7 h-7 text-brand-blue animate-pulse" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-slate-900 mb-1.5 font-display uppercase tracking-wider">Scanning Risk Vectors</h4>
                  <p className="text-xs text-slate-500 font-mono tracking-wide">{scanStep}</p>
                </div>
              </motion.div>
            )}

            {!isLoading && !result && !error && (
              <motion.div
                key="empty"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="bg-slate-50 rounded-2xl p-6 h-full flex flex-col justify-center items-center text-center gap-4 min-h-[440px] border-dashed border-2 border-slate-200"
              >
                <div className="p-4 rounded-xl bg-white border border-slate-200 text-slate-400 shadow-sm">
                  <HelpCircle className="w-9 h-9" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-slate-700 mb-1 font-display uppercase tracking-wider">Scoring Standby</h4>
                  <p className="text-xs text-slate-500 font-medium max-w-xs leading-relaxed">
                    Choose one of the quick presets above or input custom vectors on the left to evaluate ML fraud probabilities and decision calibration rules.
                  </p>
                </div>
              </motion.div>
            )}

            {!isLoading && error && (
              <motion.div
                key="error"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="bg-red-50 border border-red-200 rounded-2xl p-6 h-full flex flex-col justify-center items-center text-center gap-4 min-h-[440px]"
              >
                <div className="p-4 rounded-xl bg-red-100 border border-red-200 text-red-500 shadow-sm">
                  <AlertCircle className="w-9 h-9" />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-red-700 mb-1 font-display uppercase tracking-wider">Engine Error</h4>
                  <p className="text-xs text-red-600 font-mono">{error}</p>
                </div>
              </motion.div>
            )}

            {!isLoading && result && (
              <motion.div
                key="result"
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -15 }}
                className={`bg-white rounded-2xl p-6 border flex flex-col gap-4.5 justify-between min-h-[440px] ${getDecisionStyles(result.decision).glow}`}
              >
                {/* Mockup Transaction Audit Receipt Header */}
                <div className="flex flex-col items-center justify-center text-center pb-3 border-b border-dashed border-slate-200">
                  <span className="text-[10px] font-bold tracking-widest text-slate-400 uppercase flex items-center gap-1">
                    <Barcode className="w-3.5 h-3.5" /> Risk Control Audit Receipt
                  </span>
                  <span className="text-[9px] font-mono text-slate-500 mt-1">REF ID: {mockRefId}</span>
                  <span className="text-[8px] font-mono text-slate-400 mt-0.5">TIMESTAMP: {new Date().toISOString().replace('T', ' ').substr(0, 19)} UTC</span>
                </div>

                {/* Outcome Display */}
                <div className="flex items-center justify-between py-1">
                  <div>
                    <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider block mb-0.5 font-display">
                      Decision Outcome
                    </span>
                    <span className={`text-3xl font-black uppercase tracking-wider font-display ${getDecisionStyles(result.decision).text}`}>
                      {result.decision}
                    </span>
                  </div>
                  
                  <div className="flex flex-col items-end gap-1.5">
                    <div className={`px-3.5 py-1.5 rounded-xl flex items-center gap-2 border text-[11px] font-extrabold uppercase tracking-wide ${getDecisionStyles(result.decision).bg}`}>
                      {React.createElement(getDecisionStyles(result.decision).icon, { className: "w-4 h-4" })}
                      <span>{result.risk_level} RISK</span>
                    </div>
                    {dataSource === 'simulated' && (
                      <span className="text-[8px] text-amber-600 font-bold bg-amber-100 border border-amber-200 px-1.5 py-0.5 rounded uppercase tracking-wider">
                        Offline Sim Mode
                      </span>
                    )}
                  </div>
                </div>

                {/* Receipt Grid Info */}
                <div className="border-t border-b border-dashed border-slate-200 py-3 flex flex-col gap-2.5 font-mono text-[10px] text-slate-500">
                  <div className="flex justify-between">
                    <span>TX TYPE:</span>
                    <span className="font-bold text-slate-900">{formData.type}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>TX AMOUNT VALUE:</span>
                    <span className="font-bold text-slate-900">${formData.amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>NEURAL PROBABILITY:</span>
                    <span className="font-bold text-brand-blue">{(result.fraud_probability * 100).toFixed(2)}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span>POLICY HEURISTICS SCORE:</span>
                    <span className="font-bold text-purple-600">{result.rule_risk_score.toFixed(3)}</span>
                  </div>
                </div>

                {/* Decision Checklist */}
                <div>
                  <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider block mb-2 font-display">
                    Audit Verification Criteria
                  </span>
                  <div className="flex flex-col gap-1.5 font-mono text-[10px] text-slate-600">
                    {result.decision_basis.map((basis, idx) => (
                      <div key={idx} className="flex items-start gap-2 leading-relaxed">
                        <span className="text-brand-blue shrink-0 font-bold">[✓]</span>
                        <span>{basis}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Log Context Reasons */}
                <div className="border-t border-dashed border-slate-200 pt-3 flex flex-col gap-1.5">
                  <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider block font-display">
                    Engine Log Context
                  </span>
                  <div className="flex flex-col gap-1 font-mono text-[9px] text-slate-600 leading-normal">
                    {result.reasons.map((reason, idx) => (
                      <div key={idx} className={`flex items-start gap-1.5 ${getReasonColor(reason)}`}>
                        <Check className="w-3 h-3 shrink-0 mt-0.5 currentColor" />
                        <span>{reason}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Receipt Mockup Footer Barcode */}
                <div className="flex flex-col items-center justify-center pt-2 mt-auto text-center gap-1.5 border-t border-dashed border-slate-200">
                  <div className="h-6 w-full opacity-35 flex gap-[2px] items-center justify-center overflow-hidden">
                    {Array.from({ length: 44 }).map((_, i) => (
                      <div key={i} className="bg-slate-400 h-full" style={{ width: `${(i % 5 === 0 ? 3 : i % 3 === 0 ? 1 : 2)}px` }} />
                    ))}
                  </div>
                  <span className="text-[8px] font-mono text-slate-400 tracking-[0.25em] uppercase">RISKCOMMAND SECURE CLASS ID</span>
                </div>

              </motion.div>
            )}

          </AnimatePresence>
        </div>
      </div>
    </div>
  );
};
