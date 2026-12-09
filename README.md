# PricePilot — Smart Shopping Assistant

Find the right product without spending hours comparing prices.

PricePilot is a full-stack price intelligence, historical tracking, and AI-powered shopping assistant platform. It helps shoppers compare offers across stores, verify whether a discount is genuine, forecast upcoming price movements, and set smart target-price alerts.

## Key Capabilities

- **Multi-Store Price Comparison**: Compare current offers, shipping costs, seller ratings, and stock availability across verified retailers.
- **Historical Price Verification**: Inspect historical price charts, all-time lows, and genuine-discount scores to spot inflated "was" prices.
- **AI Price Forecasting**: Time-series, XGBoost, and Random Forest models predict near-term price direction with confidence intervals and seasonal context.
- **Conversational Shopping Assistant**: Natural-language product discovery, budget-aware filtering, spec comparison, and purchase-timing advice.
- **Smart Alerts & Wishlists**: Track target prices and receive email or push notifications when a product drops into your range.
- **Admin & Affiliate Operations**: Manage products, stores, data providers, AI model versions, audit logs, and affiliate attribution.

## Repository Structure

```text
pricepilot/
├── frontend/          # React 19 + TypeScript + Vite + Tailwind CSS + Recharts
├── backend/           # Python + FastAPI + SQLAlchemy + Alembic + Pydantic
├── ai-engine/         # Forecasting, recommendations, product matching, deal intelligence, agent
├── data-engine/       # Provider ingestion, normalization, validation, pipelines, storage
├── infrastructure/    # Docker, Nginx, AWS IaC, monitoring & observability
├── docs/              # Architecture, API reference, roadmap, progress, security & test reports
├── scripts/           # Developer tooling, LOC counter, seeders, automation helpers
└── .github/workflows/ # CI/CD pipelines for backend, frontend, security, and migrations
```

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 22+ and npm 10+
- PostgreSQL 16+ & Redis 7+ (or Docker Compose)

### 1. Environment Setup

```bash
cp .env.example .env
```

By default, `SIMULATED_DATA_MODE=true` is enabled for local development when external retail API keys are not configured. All simulated records are clearly labeled in the UI and API responses.

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
# On Windows PowerShell: .venv\Scripts\Activate.ps1
# On macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 4. Run Tests

```bash
# Backend
cd backend && pytest

# Frontend
cd frontend && npm test
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Implementation Roadmap](docs/IMPLEMENTATION_ROADMAP.md)
- [Development Progress](docs/DEVELOPMENT_PROGRESS.md)
- [LOC Report](docs/LOC_REPORT.md)
- [Contributing Guide](CONTRIBUTING.md)
