# PricePilot System Architecture

## Overview

PricePilot is structured as a modular monorepo with clear separation between the user-facing web client, the core API service, the AI/ML forecasting & recommendation engine, the data ingestion pipeline, and deployment infrastructure.

```mermaid
flowchart LR
    User["Shopper / Admin Browser"] --> Nginx["Nginx Reverse Proxy"]
    Nginx --> Frontend["React + TypeScript SPA"]
    Nginx --> Backend["FastAPI Core API"]
    Backend --> Postgres["PostgreSQL"]
    Backend --> Redis["Redis Cache & Queues"]
    Backend --> AIEngine["AI/ML Engine"]
    DataEngine["Data Engine Pipelines"] --> Postgres
    DataEngine --> Providers["Authorized Retail & Affiliate APIs"]
    Workers["Background Workers"] --> Postgres
    Workers --> Redis
```

## Module Responsibilities

1. **Frontend (`frontend/`)**: React 19, TypeScript, Vite, Tailwind CSS, TanStack Query, Zustand, React Router, and Recharts. Provides separate consumer and administrator experiences with light/dark theme support.
2. **Backend (`backend/`)**: FastAPI application organized into `api`, `core`, `models`, `schemas`, `repositories`, `services`, `middleware`, `integrations`, and `workers`.
3. **AI/ML Engine (`ai-engine/`)**: Time-series forecasting (XGBoost, Random Forest, LSTM, seasonal decomposition), product matching, deal/discount verification, recommendations (content-based, collaborative, hybrid), and conversational shopping assistant.
4. **Data Engine (`data-engine/`)**: Provider-based ingestion adapters with rate limiting, retries, schema normalization, validation, and data freshness tracking.
5. **Infrastructure (`infrastructure/`)**: Dockerfiles, Nginx routing, AWS deployment templates, Prometheus/Grafana monitoring, and structured logging.
