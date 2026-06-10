import React from 'react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  Legend, 
  Cell 
} from 'recharts';
import type { PolicyMetrics } from '../lib/api';

interface DecisionVolumeChartProps {
  metrics: PolicyMetrics;
}

export const DecisionVolumeChart: React.FC<DecisionVolumeChartProps> = ({ metrics }) => {
  const { decision_counts } = metrics;
  
  const decisionData = [
    { name: 'Allow', count: decision_counts.allow, color: '#16A34A', grad: 'url(#volAllowGrad)' },
    { name: 'Review', count: decision_counts.review, color: '#D97706', grad: 'url(#volReviewGrad)' },
    { name: 'Block', count: decision_counts.block, color: '#DC2626', grad: 'url(#volBlockGrad)' },
  ];

  return (
    <div className="flex-1 min-h-[300px] w-full h-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={decisionData} margin={{ top: 20, right: 10, left: 10, bottom: 5 }}>
          <defs>
            <linearGradient id="volAllowGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#16A34A" stopOpacity={0.8} />
              <stop offset="100%" stopColor="#16A34A" stopOpacity={0.15} />
            </linearGradient>
            <linearGradient id="volReviewGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#D97706" stopOpacity={0.8} />
              <stop offset="100%" stopColor="#D97706" stopOpacity={0.15} />
            </linearGradient>
            <linearGradient id="volBlockGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#DC2626" stopOpacity={0.8} />
              <stop offset="100%" stopColor="#DC2626" stopOpacity={0.15} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis 
            dataKey="name" 
            stroke="#475569" 
            fontSize={11} 
            tickLine={false}
            axisLine={false}
            dy={8}
          />
          <YAxis 
            stroke="#475569" 
            fontSize={11} 
            scale="log" 
            domain={[1, 100000]} 
            allowDataOverflow 
            tickLine={false}
            axisLine={false}
            dx={-8}
          />
          <Tooltip 
            cursor={{ fill: '#F1F5F9' }}
            contentStyle={{ 
              background: '#FFFFFF', 
              borderColor: '#E2E8F0', 
              borderRadius: '14px',
              boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
              fontFamily: 'Outfit, sans-serif'
            }}
            labelStyle={{ color: '#0F172A', fontWeight: 'bold' }}
            itemStyle={{ color: '#475569', fontSize: '12px' }}
          />
          <Bar dataKey="count" radius={[6, 6, 0, 0]} maxBarSize={60}>
            {decisionData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.grad} stroke={entry.color} strokeWidth={1} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

interface ProportionalDecisionChartProps {
  metrics: PolicyMetrics;
}

export const ProportionalDecisionChart: React.FC<ProportionalDecisionChartProps> = ({ metrics }) => {
  const { decision_by_true_label } = metrics;
  
  const totalFraud = decision_by_true_label.fraud.allow + decision_by_true_label.fraud.review + decision_by_true_label.fraud.block;
  const totalLegit = decision_by_true_label.legitimate.allow + decision_by_true_label.legitimate.review + decision_by_true_label.legitimate.block;

  const proportionalData = [
    {
      name: 'Fraud (Actual)',
      Allow: parseFloat(((decision_by_true_label.fraud.allow / totalFraud) * 100).toFixed(2)),
      Review: parseFloat(((decision_by_true_label.fraud.review / totalFraud) * 100).toFixed(2)),
      Block: parseFloat(((decision_by_true_label.fraud.block / totalFraud) * 100).toFixed(2)),
      rawAllow: decision_by_true_label.fraud.allow,
      rawReview: decision_by_true_label.fraud.review,
      rawBlock: decision_by_true_label.fraud.block,
    },
    {
      name: 'Legitimate (Actual)',
      Allow: parseFloat(((decision_by_true_label.legitimate.allow / totalLegit) * 100).toFixed(2)),
      Review: parseFloat(((decision_by_true_label.legitimate.review / totalLegit) * 100).toFixed(2)),
      Block: parseFloat(((decision_by_true_label.legitimate.block / totalLegit) * 100).toFixed(2)),
      rawAllow: decision_by_true_label.legitimate.allow,
      rawReview: decision_by_true_label.legitimate.review,
      rawBlock: decision_by_true_label.legitimate.block,
    }
  ];

  return (
    <div className="flex-1 min-h-[300px] w-full h-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={proportionalData} margin={{ top: 20, right: 10, left: 10, bottom: 5 }}>
          <defs>
            <linearGradient id="propAllowGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#16A34A" stopOpacity={0.8} />
              <stop offset="100%" stopColor="#16A34A" stopOpacity={0.2} />
            </linearGradient>
            <linearGradient id="propReviewGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#D97706" stopOpacity={0.8} />
              <stop offset="100%" stopColor="#D97706" stopOpacity={0.2} />
            </linearGradient>
            <linearGradient id="propBlockGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#DC2626" stopOpacity={0.8} />
              <stop offset="100%" stopColor="#DC2626" stopOpacity={0.2} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis 
            dataKey="name" 
            stroke="#475569" 
            fontSize={11} 
            tickLine={false}
            axisLine={false}
            dy={8}
          />
          <YAxis 
            stroke="#475569" 
            fontSize={11} 
            tickFormatter={(v) => `${v}%`} 
            tickLine={false}
            axisLine={false}
            dx={-8}
          />
          <Tooltip 
            cursor={{ fill: '#F1F5F9' }}
            contentStyle={{ 
              background: '#FFFFFF', 
              borderColor: '#E2E8F0', 
              borderRadius: '14px',
              boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
              fontFamily: 'Outfit, sans-serif'
            }}
            formatter={(value: any, name: any, props: any) => {
              const rawVal = props.payload[`raw${name}`];
              return [`${value}% (${rawVal.toLocaleString()} cases)`, name];
            }}
          />
          <Legend 
            verticalAlign="top" 
            height={36} 
            iconType="circle"
            iconSize={8}
            wrapperStyle={{ fontSize: '11px', fontFamily: 'Outfit, sans-serif', color: '#475569' }} 
          />
          <Bar dataKey="Allow" stackId="a" fill="url(#propAllowGrad)" stroke="#16A34A" strokeWidth={1} maxBarSize={70} />
          <Bar dataKey="Review" stackId="a" fill="url(#propReviewGrad)" stroke="#D97706" strokeWidth={1} maxBarSize={70} />
          <Bar dataKey="Block" stackId="a" fill="url(#propBlockGrad)" stroke="#DC2626" strokeWidth={1} maxBarSize={70} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

