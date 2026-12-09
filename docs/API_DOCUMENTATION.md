# PricePilot API Documentation

Base URL: `/api/v1` (plus root `/health` and `/metrics`).

## System & Observability

- `GET /health` — Service liveness probe.
- `GET /metrics` — Prometheus-format HTTP request counts and average endpoint latencies.
- `GET /api/v1/health` — API v1 liveness probe.
- `GET /api/v1/system/health/deep` — Verifies live SQL database connectivity (`SELECT 1`) and optional Redis availability.

## Authentication & Profile (`/api/v1/auth`)

- `POST /auth/register` — Register a new shopper account, create a default wishlist, and return JWT access/refresh tokens.
- `POST /auth/login` — Sign in with email and password.
- `POST /auth/refresh` — Rotate a valid refresh token for a new token pair.
- `POST /auth/logout` — Revoke the active refresh token (Bearer auth required).
- `POST /auth/verify-email` — Consume a one-time email verification token.
- `POST /auth/password-reset/request` — Issue a one-time password reset token.
- `POST /auth/password-reset/confirm` — Complete password reset with token and new password.
- `GET /auth/me` — Fetch the authenticated user's profile.
- `PATCH /auth/me` — Update `full_name`, `preferred_currency`, or `avatar_url`.

## Product Discovery & Comparison (`/api/v1/catalog`)

- `GET /catalog/products` — Search and filter products (`q`, `category`, `brand`, `min_price`, `max_price`, `in_stock_only`, `sort_by`, `page`, `page_size`).
- `GET /catalog/products/{slug}` — Full product details, specs, multi-store offers sorted by total landed cost, price history, and similar products.
- `GET /catalog/compare?slugs=a,b` — Side-by-side comparison for up to 4 products.
- `GET /catalog/categories` — List product categories.
- `GET /catalog/brands` — List product brands.
- `POST /catalog/sync-simulated` — Populate clearly labeled simulated development products when `SIMULATED_DATA_MODE=true`.

## Price Tracking, Wishlists & Notifications (`/api/v1/tracking`)

- `GET /tracking/alerts` — List active/inactive price alerts with current best prices.
- `POST /tracking/alerts` — Create a target-price alert for a variant.
- `PATCH /tracking/alerts/{alert_id}` — Update target price or notification channels.
- `DELETE /tracking/alerts/{alert_id}` — Remove a price alert.
- `POST /tracking/alerts/evaluate` — Evaluate active alerts against current in-stock offers and emit notifications.
- `GET /tracking/wishlists` — Fetch default wishlist items and current best prices.
- `POST /tracking/wishlists/items` — Save a variant to the wishlist.
- `DELETE /tracking/wishlists/items/{item_id}` — Remove a wishlist item.
- `GET /tracking/notifications` — List recent user notifications.
- `POST /tracking/notifications/{notification_id}/read` — Mark a notification as read.
- `POST /tracking/notifications/read-all` — Mark all unread notifications as read.

## AI Forecasting & Discount Intelligence (`/api/v1/intelligence`)

- `GET /intelligence/products/{slug}/forecast?horizon_days=14` — Run the Random Forest + Gradient Boosting price forecaster and genuine-discount check.
- `GET /intelligence/deals` — Rank catalog products by genuine-discount score and flag inflated list prices.

## AI Shopping Assistant & Recommendations (`/api/v1/assistant`)

- `GET /assistant/recommendations` — Hybrid content, budget, discount, and popularity recommendations (`q`, `max_budget`, `limit`).
- `POST /assistant/chat` — Natural-language shopping query with budget extraction and explainable product matches.

## Premium Subscriptions & Affiliates (`/api/v1/commerce`)

- `GET /commerce/plans` — List Free and PricePilot Pro plans.
- `GET /commerce/subscription` — Fetch current user's subscription.
- `POST /commerce/subscription/checkout` — Upgrade to PricePilot Pro (`monthly` or `yearly`).
- `POST /commerce/affiliates/click/{mapping_id}` — Record an outbound affiliate click and return an attributed URL.
- `POST /commerce/affiliates/conversions` — Record a confirmed affiliate conversion (Admin only).
- `GET /commerce/affiliates/analytics` — Aggregate clicks, conversions, and commissions (Admin only).

## Administration Console (`/api/v1/admin`, Admin role required)

- `GET /admin/overview` — Platform metrics across users, catalog, alerts, AI models, and revenue.
- `GET /admin/users` / `PATCH /admin/users/{user_id}` — List and manage user status and roles.
- `GET /admin/stores` / `PATCH /admin/stores/{store_id}` — List and pause/enable store feeds.
- `GET /admin/models` — List registered AI model versions and evaluation metrics.
- `GET /admin/audit-logs` — Inspect security and administrative audit trail.
