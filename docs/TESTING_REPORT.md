# PricePilot Testing Report

## Automated Test Suites

### Backend (`pytest -v backend`) — 28 Passed

- **Health & System**: `test_health.py`, `test_system_health.py` (liveness + deep DB/Redis readiness).
- **Database & Constraints**: `test_models.py` (28 ORM tables, relationships, check constraints).
- **Security & Middleware**: `test_security.py`, `test_middleware.py` (bcrypt, JWT roundtrip/expiry, security headers, `/metrics`, rate limiting).
- **Auth & Users**: `test_user_repository.py`, `test_auth_api.py` (register, duplicate 409, login, profile update, RBAC 403, refresh rotation, logout, password reset).
- **Data Ingestion**: `test_data_ingestion.py` (slugify, validation, exponential-backoff retries, simulated catalog sync).
- **Catalog & Comparison**: `test_catalog_api.py` (search, brand filter, multi-store landed-cost sorting, price history, side-by-side compare).
- **Tracking & Alerts**: `test_tracking_api.py` (wishlists, target-price alerts, alert evaluator notifications, read tracking).
- **AI Engine & Intelligence**: `test_intelligence_api.py`, `test_assistant_api.py` (Random Forest + Gradient Boosting forecaster, evaluation metrics, inflated list-price detection, budget extraction, hybrid recommendations, chat).
- **Commerce & Admin**: `test_commerce_api.py`, `test_admin_api.py` (subscriptions, affiliate click/conversion attribution, admin overview, store toggle, audit logs).

### Frontend (`npm test` / Vitest) — 9 Passed Across 8 Files

- `App.test.tsx`, `Button.test.tsx`, `themeStore.test.ts`, `ProductCard.test.tsx`, `AlertsPage.test.tsx`, `DealsPage.test.tsx`, `AssistantPage.test.tsx`, `PricingPage.test.tsx`.

### Static Analysis & Builds

- Backend: `ruff check .` and `mypy app` pass with 0 errors.
- Frontend: `tsc --noEmit` and `vite build` pass with 0 errors.
