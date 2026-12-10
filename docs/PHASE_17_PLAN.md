# Phase 17 – AI Shopping Assistant (10-PR Plan)

## Objective
Upgrade the PricePilot conversational shopping assistant into a multi-turn, grounded, explainable shopping agent in `ai-engine/pricepilot_ai/shopping_agent/` integrated with backend APIs and the `/assistant` frontend.

## Planned Pull Requests (#41 – #50)

| Order | Branch | Title | Key Deliverables | Acceptance Criteria |
|---|---|---|---|---|
| 1 (#41) | `feature/phase17-agent-architecture` | Agent architecture & session contracts | `ai-engine/pricepilot_ai/shopping_agent/agent_core.py`, tests, Phase 17 plan | Defines message/turn/context/result contracts and extensible pipeline orchestrator. |
| 2 (#42) | `feature/phase17-nlu-intent` | Natural-language understanding & intent parser | `ai-engine/pricepilot_ai/shopping_agent/nlu.py`, tests | Extracts multi-intent, categories, brands, attributes, and urgency signals. |
| 3 (#43) | `feature/phase17-budget-extraction` | Budget & constraint extraction | `ai-engine/pricepilot_ai/shopping_agent/budget_parser.py`, tests | Parses min/max/range budgets, k-suffixes, soft targets, and discount thresholds. |
| 4 (#44) | `feature/phase17-product-search-integration` | Catalog search & spec filtering | `ai-engine/pricepilot_ai/shopping_agent/catalog_retriever.py`, tests | Filters and ranks real catalog candidates against parsed constraints and specs. |
| 5 (#45) | `feature/phase17-comparison-reasoning` | Product comparison reasoning | `ai-engine/pricepilot_ai/shopping_agent/comparison_reasoner.py`, tests | Produces structured spec/price trade-off summaries and winner highlights. |
| 6 (#46) | `feature/phase17-price-intelligence-integration` | Price intelligence & timing advice | `ai-engine/pricepilot_ai/shopping_agent/price_advisor.py`, tests | Integrates Phase 15 trend/value scoring and Phase 16 confidence into advice. |
| 7 (#47) | `feature/phase17-conversation-memory` | Context-aware multi-turn memory | `ai-engine/pricepilot_ai/shopping_agent/memory.py`, tests | Tracks conversation state and resolves follow-up refinements across turns. |
| 8 (#48) | `feature/phase17-recommendation-explanations` | Explainable recommendations & citations | `ai-engine/pricepilot_ai/shopping_agent/explainer.py`, tests | Grounds every recommendation in real price/store/spec citations. |
| 9 (#49) | `feature/phase17-safety-validation` | Safety & grounded response validation | `ai-engine/pricepilot_ai/shopping_agent/guardrails.py`, tests | Blocks prompt injection, ungrounded prices/products, and enforces clean tone. |
| 10 (#50) | `feature/phase17-assistant-integration-ui` | Complete assistant integration & UI | `backend/app/api/v1/assistant.py`, schemas, `AssistantPage.tsx`, tests | End-to-end multi-turn API, citations UI, full regression, Phase 17 verification. |
