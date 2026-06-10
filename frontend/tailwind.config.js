/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          blue: '#2563EB',
          purple: '#6366f1',
          teal: '#0d9488',
          cyan: '#06b6d4',
          indigo: '#4f46e5',
        },
        risk: {
          allow: '#16A34A',
          review: '#D97706',
          block: '#DC2626',
          neutral: '#64748B',
        },
        fintech: {
          bg: '#F8FAFC',
          card: '#FFFFFF',
          panel: '#FFFFFF',
          border: '#E2E8F0',
          glow: 'rgba(37, 99, 235, 0.05)',
          slate: '#0F172A',
          borderHover: '#CBD5E1',
        }
      },
      boxShadow: {
        'glass': '0 10px 30px rgba(15, 23, 42, 0.08)',
        'glass-glow': '0 10px 30px rgba(15, 23, 42, 0.08)',
        'glow-allow': '0 10px 30px rgba(22, 163, 74, 0.08)',
        'glow-review': '0 10px 30px rgba(217, 119, 6, 0.08)',
        'glow-block': '0 10px 30px rgba(220, 38, 38, 0.08)',
        'glow-cyan': '0 10px 30px rgba(6, 182, 212, 0.08)',
        'panel-light': 'inset 0 1px 0 0 rgba(255, 255, 255, 0.8)',
      },
      fontFamily: {
        sans: ['Inter', 'Outfit', 'system-ui', 'sans-serif'],
        display: ['Outfit', 'Inter', 'system-ui', 'sans-serif'],
      },
      animation: {
        'border-spin': 'spin 5s linear infinite',
        'pulse-glow': 'pulseGlow 3s ease-in-out infinite',
        'shimmer': 'shimmer 2.5s infinite linear',
        'mesh-glow': 'meshGlow 15s ease infinite',
      },
      keyframes: {
        pulseGlow: {
          '0%, 100%': { opacity: 0.8 },
          '50%': { opacity: 1 },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        meshGlow: {
          '0%, 100%': { transform: 'translate(0px, 0px) scale(1)' },
          '33%': { transform: 'translate(10px, -10px) scale(1.02)' },
          '66%': { transform: 'translate(-10px, 10px) scale(0.98)' },
        }
      }
    },
  },
  plugins: [],
};
