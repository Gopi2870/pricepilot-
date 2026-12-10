# Phase 21 Plan — Frontend Intelligence Dashboards, User & Admin Experience

Phase 21 connects PricePilot's Phase 15–20 backend intelligence, forecasting, recommendation, monetization, and data pipeline APIs to polished, humanized React + TypeScript user and administrator experiences, strictly following the **10 GitHub Pull Requests Per Phase Development Protocol** (PRs #81–#90).

## Planned Pull Requests (10 / 10)

| PR # | Branch | Title | Key Deliverables | Acceptance Criteria |
|---|---|---|---|---|
| #81 | `feature/phase21-plan-roadmap` | Phase 21 plan & Phase 20 metrics sync | `docs/PHASE_21_PLAN.md`, updated roadmap, progress, LOC report, PR tracker | All 10 PRs defined; Phase 20 verified at 21,987 LOC & 128 backend tests |
| #82 | `feature/phase21-intelligence-api-client` | Typed frontend intelligence & pipeline API client | `frontend/src/services/intelligenceClient.ts`, `frontend/src/hooks/useIntelligence.ts`, Vitest tests | Strongly typed requests/responses for forecasting, recommendations, pipelines, revenue |
| #83 | `feature/phase21-recommendations-page` | Personalized Recommendations & Budget Optimizer UI | `frontend/src/pages/RecommendationsPage.tsx`, route & nav integration, Vitest tests | Displays hybrid recommendations, budget optimizer, and feedback actions |
| #84 | `feature/phase21-forecast-chart-widget` | AI Price Forecast & Confidence Band widget | `frontend/src/components/intelligence/PriceForecastPanel.tsx`, Recharts chart, Vitest tests | Renders buy/wait guidance, confidence interval band, and horizon selector |
| #85 | `feature/phase21-comparison-matrix-ui` | Multi-store Comparison Matrix & Value Score UI | `frontend/src/components/catalog/ComparisonMatrixTable.tsx`, Vitest tests | Highlights cheapest store, shipping cost, and spec winners |
| #86 | `feature/phase21-alert-rule-editor` | Enhanced Wishlist & Price Alert Rule Editor | `frontend/src/components/tracking/AlertRuleEditor.tsx`, Vitest tests | Target price validation, percentage-drop helper, humanized copy |
| #87 | `feature/phase21-user-profile-page` | User Profile & Notification Preferences Page | `frontend/src/pages/ProfilePage.tsx`, route wiring, Vitest tests | Email/push alert toggles, weekly summary settings, role badge |
| #88 | `feature/phase21-admin-pipelines-console` | Admin Data Pipelines, Freshness SLA & DLQ Console | `frontend/src/pages/admin/AdminPipelinesPage.tsx`, route wiring, Vitest tests | Displays provider SLA status, DLQ counts, and one-click replay trigger |
| #89 | `feature/phase21-admin-revenue-console` | Admin Revenue, Affiliate & Subscription Console | `frontend/src/pages/admin/AdminRevenuePage.tsx`, route wiring, Vitest tests | Visualizes MRR, affiliate clicks/conversions, and provider attribution |
| #90 | `feature/phase21-ui-polish-regression` | Accessibility, 404 recovery & full Phase 21 regression | `frontend/src/pages/NotFoundPage.tsx`, aria polish, full Vitest & pytest verification | All frontend & backend lint, typecheck, build, and test suites pass |
