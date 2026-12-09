# Changelog

All notable changes to PricePilot are documented in this file.

## [0.2.0] - 2026-12-09

### Added
- Database schema with 28 ORM models and Alembic migrations (PR #1).
- JWT + refresh token rotation, RBAC, password recovery, and user profiles (PR #2, PR #3).
- Frontend design system, light/dark themes, and consumer/admin layouts (PR #4).
- Data-engine provider abstraction, normalization, validation, and simulated catalog sync (PR #5).
- Product discovery, multi-store comparison, Recharts price history, and side-by-side compare (PR #6, PR #7).
- Price alerts, wishlists, alert evaluator worker, and notifications UI (PR #8, PR #9).
- AI price forecaster (Random Forest + Gradient Boosting) and genuine-discount analyzer (PR #10, PR #11).
- Hybrid recommendation engine and conversational AI shopping assistant (PR #12, PR #13).
- Premium Free/Pro subscriptions, affiliate click/conversion attribution, and Admin Console (PR #14, PR #15, PR #16).
- Security headers, rate limiting, Prometheus `/metrics`, AWS Terraform IaC, and deep health check (PR #17, PR #18).
- Full API, Security, Testing, and Deployment documentation (PR #19).

## [0.1.0] - 2026-12-09

### Added
- Initial monorepo structure, environment configuration, architecture documentation, and LOC reporting script.
