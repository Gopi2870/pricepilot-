# Phase 19 – Monetization and Affiliate Engine (10-PR Plan)

## Objective
Implement production-grade subscription entitlements, billing/payment provider abstractions, Stripe-compatible webhook verification, subscription lifecycle management, affiliate network adapters, click attribution, and SaaS/affiliate revenue analytics.

## Planned Pull Requests (#61 – #70)

| Order | Branch | Title | Key Deliverables | Acceptance Criteria |
|---|---|---|---|---|
| 1 (#61) | `feature/phase19-subscription-architecture` | Subscription & entitlement architecture | `backend/app/services/monetization/entitlements.py`, tests, Phase 19 plan | Enforces Free vs. Premium quotas (alerts, forecast horizon, assistant queries) and usage checks. |
| 2 (#62) | `feature/phase19-plan-catalog` | Free & Premium plan catalog & billing math | `backend/app/services/monetization/plans.py`, tests | Defines monthly/annual plans, savings %, proration, and trial eligibility. |
| 3 (#63) | `feature/phase19-payment-provider` | Payment provider & Stripe test adapter | `backend/app/services/monetization/payment_provider.py`, tests | PaymentProvider protocol, idempotent checkout session creation, and test adapter. |
| 4 (#64) | `feature/phase19-webhook-verification` | Webhook signature verification & dispatch | `backend/app/services/monetization/webhooks.py`, tests | Verifies HMAC-SHA256 `t=...,v1=...` signatures, replay tolerance, and idempotent events. |
| 5 (#65) | `feature/phase19-subscription-lifecycle` | Subscription lifecycle state machine | `backend/app/services/monetization/lifecycle.py`, tests | Handles trial, active, past_due, canceled, and renewal transitions persisted in DB. |
| 6 (#66) | `feature/phase19-affiliate-providers` | Affiliate network provider adapters | `backend/app/services/monetization/affiliate_providers.py`, tests | Network adapters (Amazon, Impact, CJ, Demo) with tag injection and commission rates. |
| 7 (#67) | `feature/phase19-affiliate-link-manager` | Affiliate link management & URL sanitizer | `backend/app/services/monetization/link_manager.py`, tests | Builds safe, signed outbound tracking URLs and blocks open-redirect schemes. |
| 8 (#68) | `feature/phase19-click-attribution` | Click & conversion attribution engine | `backend/app/services/monetization/attribution.py`, tests | Enforces 30-day attribution window, click deduplication, and conversion reconciliation. |
| 9 (#69) | `feature/phase19-revenue-analytics` | SaaS & affiliate revenue analytics | `backend/app/services/monetization/revenue_analytics.py`, tests | Computes MRR, ARR, ARPU, churn, EPC, conversion rate, and store/tier breakdowns. |
| 10 (#70) | `feature/phase19-monetization-api-ui` | Monetization & affiliate APIs & UI | `backend/app/api/v1/monetization.py`, schemas, tests | End-to-end monetization APIs, full regression suite, Phase 19 verification. |
