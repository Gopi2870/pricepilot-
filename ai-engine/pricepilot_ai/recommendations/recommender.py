"""Content-based, popularity-aware, and budget-constrained hybrid recommendations."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower()))


@dataclass(frozen=True, slots=True)
class CandidateProduct:
    """Normalized product candidate passed to the hybrid recommender."""

    product_id: str
    slug: str
    title: str
    brand: str
    category: str
    price: Decimal
    discount_percent: float = 0.0
    popularity_score: float = 0.5
    specs: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RankedRecommendation:
    """Scored product recommendation with an explainable reason."""

    product_id: str
    slug: str
    title: str
    price: Decimal
    score: float
    strategy: str
    reason: str


def recommend_products(
    candidates: list[CandidateProduct],
    *,
    query: str | None = None,
    max_budget: Decimal | None = None,
    preferred_categories: set[str] | None = None,
    limit: int = 5,
) -> list[RankedRecommendation]:
    """Rank candidate products using content similarity, budget fit, and deal quality."""
    query_tokens = _tokenize(query) if query else set()
    pref_cats = {c.lower() for c in preferred_categories} if preferred_categories else set()

    scored: list[RankedRecommendation] = []
    for item in candidates:
        if max_budget is not None and item.price > max_budget:
            continue

        item_text = " ".join(
            [
                item.title,
                item.brand,
                item.category,
                " ".join(f"{k} {v}" for k, v in item.specs.items()),
            ]
        )
        item_tokens = _tokenize(item_text)

        content_score = 0.0
        if query_tokens:
            overlap = len(query_tokens & item_tokens)
            content_score = overlap / max(len(query_tokens), 1)

        cat_boost = 0.25 if item.category.lower() in pref_cats else 0.0
        deal_boost = min(0.25, max(0.0, item.discount_percent / 100.0))
        collab_score = max(0.0, min(1.0, item.popularity_score)) * 0.25

        total_score = round(
            min(1.0, 0.45 * content_score + cat_boost + deal_boost + collab_score),
            4,
        )

        reasons: list[str] = []
        if content_score > 0.2:
            reasons.append("matches what you asked for")
        if max_budget is not None:
            reasons.append(f"fits your ${max_budget} budget")
        if item.discount_percent >= 10:
            reasons.append(f"currently {item.discount_percent:.0f}% off")
        if not reasons:
            reasons.append("strong overall value in its category")

        reason_text = f"{item.title} " + " and ".join(reasons) + "."
        scored.append(
            RankedRecommendation(
                product_id=item.product_id,
                slug=item.slug,
                title=item.title,
                price=item.price,
                score=total_score,
                strategy="hybrid_content_budget_v1",
                reason=reason_text,
            )
        )

    scored.sort(key=lambda r: r.score, reverse=True)
    return scored[:limit]
