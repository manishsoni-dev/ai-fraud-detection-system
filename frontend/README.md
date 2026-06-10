# AI Fraud Detection — React Dashboard

A premium React + TypeScript frontend dashboard for the AI Fraud Detection System. Connects to the FastAPI backend for live data, with graceful offline fallback to simulated mock data.

## Tech Stack

- **React 18** + **TypeScript**
- **Vite** — fast dev server and production builds
- **Tailwind CSS** — utility-first styling
- **Recharts** — composable chart library

## Quick Start

### 1. Install dependencies

```bash
npm install
```

### 2. Configure API base URL (optional)

Copy the example env file and edit if your backend runs on a different port:

```bash
cp .env.example .env
# Edit VITE_API_BASE_URL if needed
```

Default `.env.example`:
```
VITE_API_BASE_URL=http://127.0.0.1:8000
```

### 3. Start the dev server

```bash
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

The dashboard will automatically try to connect to the FastAPI backend. If the backend is offline, it falls back to realistic mock data so the UI remains fully explorable.

### 4. Production build

```bash
npm run build
```

Build output goes to `dist/`. Serve with any static host (Nginx, Vercel, Firebase Hosting, etc.).

## Pages

| Route | Description |
|-------|-------------|
| `/` | Executive Overview — key metrics and decision distribution |
| `/decision-breakdown` | Allow / Review / Block breakdown with charts |
| `/policy-calibration` | Threshold sweep results and recommended thresholds |
| `/rule-diagnostics` | False-review analysis by rule trigger |
| `/error-analysis` | Missed frauds, false blocks, and false reviews |
| `/live-simulator` | Real-time transaction scoring form |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Base URL of the FastAPI backend |

## Scripts Reference

| Command | Description |
|---------|-------------|
| `npm run dev` | Start Vite dev server with HMR |
| `npm run build` | Type-check + production bundle |
| `npm run preview` | Preview the production build locally |
| `npm run lint` | Run ESLint |
