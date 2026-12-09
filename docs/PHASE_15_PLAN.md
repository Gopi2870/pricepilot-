# Phase 15 Plan — Product Intelligence Engine (10 PRs)

## Objective
Build a modular, independently testable Product Intelligence Engine covering product identification, normalization, similarity matching, variant resolution, specification extraction, cross-store mapping, comparison, value scoring, price trend analysis, and API/UI integration.

## Planned Pull Requests

| Order | Branch | Scope | Acceptance Criteria | Depends On |
|---:|---|---|---|---|
| 1 | `feature/phase15-product-identification` | GTIN/UPC/EAN validation, model/MPN/ASIN extraction, canonical fingerprint | Valid check-digit verification & unit tests pass | None |
| 2 | `feature/phase15-product-normalization` | Brand alias mapping, unit standardization, noise stripping | Deterministic canonical titles & unit tests pass | PR 1 |
| 3 | `feature/phase15-similarity-matching` | Token Jaccard, char n-gram cosine, weighted attribute similarity | Similarity scoring & threshold tests pass | PR 2 |
| 4 | `feature/phase15-variant-matching` | Variant attribute parser & multi-attribute compatibility scoring | Matching/rejecting storage & color variants passes | PR 2, PR 3 |
| 5 | `feature/phase15-spec-extraction` | Structured spec extraction (RAM, storage, display, battery, etc.) | Extracts specs from real retail titles/descriptions | PR 2 |
| 6 | `feature/phase15-cross-store-mapping` | DB-backed `CrossStoreMapper` resolving offers to canonical variants | Integration tests persist & match across stores | PR 1–5 |
| 7 | `feature/phase15-comparison-engine` | Spec diffing, winner-per-attribute, landed-cost matrix | Multi-product comparison matrix unit tests pass | PR 5 |
| 8 | `feature/phase15-value-scoring` | 0–100 best-value score combining price, history, trust, reviews | Weighted scoring & boundary tests pass | PR 6 |
| 9 | `feature/phase15-price-trend-analysis` | 7d/30d/90d moving averages, volatility, slope, trend summary | Time-series trend & summary tests pass | None |
| 10 | `feature/phase15-intelligence-api-ui` | `/api/v1/product-intelligence/*` endpoints + frontend insights card | Backend + frontend tests & CI pass | PR 6–9 |
