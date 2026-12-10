# Phase 18 – Recommendation Engine (10-PR Plan)

## Objective
Build a modular, explainable hybrid recommendation engine in `ai-engine/pricepilot_ai/recommendations/` combining user preference profiling, product feature embeddings, collaborative filtering, budget optimization, and offline evaluation metrics.

## Planned Pull Requests (#51 – #60)

| Order | Branch | Title | Key Deliverables | Acceptance Criteria |
|---|---|---|---|---|
| 1 (#51) | `feature/phase18-user-preference-profiles` | User preference profiling | `ai-engine/pricepilot_ai/recommendations/user_profiles.py`, tests, Phase 18 plan | Builds category, brand, and price-sensitivity profiles from user interactions. |
| 2 (#52) | `feature/phase18-product-embeddings` | Product feature embeddings | `ai-engine/pricepilot_ai/recommendations/embeddings.py`, tests | Encodes text tokens + price/discount features into normalized vectors for cosine similarity. |
| 3 (#53) | `feature/phase18-content-based-filtering` | Content-based filtering | `ai-engine/pricepilot_ai/recommendations/content_based.py`, tests | Scores candidates against user/seed embeddings with category & attribute matching. |
| 4 (#54) | `feature/phase18-collaborative-filtering` | Collaborative filtering | `ai-engine/pricepilot_ai/recommendations/collaborative.py`, tests | Item-item collaborative filtering with user interaction matrix and cold-start fallback. |
| 5 (#55) | `feature/phase18-hybrid-engine` | Hybrid recommendation engine | `ai-engine/pricepilot_ai/recommendations/hybrid.py`, tests | Adaptively blends content-based, collaborative, and deal/popularity signals. |
| 6 (#56) | `feature/phase18-budget-optimization` | Budget & bundle optimization | `ai-engine/pricepilot_ai/recommendations/budget_optimizer.py`, tests | Optimizes single-item value and multi-item baskets within a total budget cap. |
| 7 (#57) | `feature/phase18-personalized-ranking` | Personalized MMR re-ranking | `ai-engine/pricepilot_ai/recommendations/reranker.py`, tests | Applies Maximal Marginal Relevance diversity and explainable factor attribution. |
| 8 (#58) | `feature/phase18-feedback-collection` | Feedback collection & affinity updates | `ai-engine/pricepilot_ai/recommendations/feedback.py`, tests | Processes click, wishlist, alert, dismiss, and purchase signals to update profiles. |
| 9 (#59) | `feature/phase18-recommendation-evaluation` | Offline recommendation evaluation | `ai-engine/pricepilot_ai/recommendations/evaluation.py`, tests | Computes Precision@K, Recall@K, NDCG@K, MRR, coverage, and diversity. |
| 10 (#60) | `feature/phase18-production-integration` | Production recommendation APIs & UI | `backend/app/api/v1/recommendations.py`, schemas, UI feed, regression tests | End-to-end API endpoints, UI integration, full regression, Phase 18 verification. |
