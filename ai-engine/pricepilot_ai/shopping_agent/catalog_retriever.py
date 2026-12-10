"""Catalog retrieval and spec-aware candidate filtering for the AI Shopping Assistant."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.shopping_agent.budget_parser import BudgetConstraints
from pricepilot_ai.shopping_agent.nlu import NLUAnalysis


@dataclass(frozen=True, slots=True)
class RetrievalResult:
    """Filtered and ranked catalog candidates with matching diagnostics."""

    matches: list[CandidateProduct] = field(default_factory=list)
    strict_count: int = 0
    used_flex_budget: bool = False
    matched_attributes: dict[str, list[str]] = field(default_factory=dict)


def _passes_budget(
    candidate: CandidateProduct,
    budget: BudgetConstraints,
    *,
    max_cap: Decimal | None,
) -> bool:
    if budget.min_price is not None and candidate.price < budget.min_price:
        return False
    if max_cap is not None and candidate.price > max_cap:
        return False
    return not (
        budget.min_discount_percent is not None
        and candidate.discount_percent < budget.min_discount_percent
    )


def _score_candidate(
    candidate: CandidateProduct,
    nlu: NLUAnalysis,
) -> tuple[float, list[str]]:
    title_l = candidate.title.lower()
    brand_l = candidate.brand.lower()
    cat_l = candidate.category.lower()
    specs_text = " ".join(f"{k} {v}" for k, v in candidate.specs.items()).lower()
    haystack = f"{title_l} {brand_l} {cat_l} {specs_text}"

    score = 0.25 * candidate.popularity_score + 0.01 * min(40.0, candidate.discount_percent)
    if nlu.brands:
        if any(b.lower() == brand_l for b in nlu.brands):
            score += 0.40
        else:
            score -= 0.05

    if nlu.categories and any(c.rstrip("s") in cat_l or cat_l in c for c in nlu.categories):
        score += 0.35

    matched_attrs: list[str] = []
    for attr in nlu.attributes:
        if attr in haystack:
            matched_attrs.append(attr)
            score += 0.18

    if nlu.keywords:
        kw_hits = sum(1 for kw in nlu.keywords if kw in haystack)
        score += 0.35 * (kw_hits / len(nlu.keywords))

    return score, matched_attrs


def retrieve_matching_candidates(
    candidates: Sequence[CandidateProduct],
    nlu: NLUAnalysis,
    budget: BudgetConstraints,
    *,
    limit: int = 5,
) -> RetrievalResult:
    """Filter and rank catalog products against NLU entities and budget constraints."""
    strict_pool = [
        c for c in candidates if _passes_budget(c, budget, max_cap=budget.max_price)
    ]
    used_flex = False
    working_pool = strict_pool

    if not working_pool and budget.flex_max_price is not None:
        working_pool = [
            c
            for c in candidates
            if _passes_budget(c, budget, max_cap=budget.flex_max_price)
        ]
        used_flex = bool(working_pool)

    scored: list[tuple[float, CandidateProduct, list[str]]] = []
    for candidate in working_pool:
        score, attrs = _score_candidate(candidate, nlu)
        scored.append((score, candidate, attrs))

    scored.sort(key=lambda item: (-item[0], item[1].price))
    top_items = scored[:limit]

    return RetrievalResult(
        matches=[item[1] for item in top_items],
        strict_count=len(strict_pool),
        used_flex_budget=used_flex,
        matched_attributes={item[1].slug: item[2] for item in top_items if item[2]},
    )
