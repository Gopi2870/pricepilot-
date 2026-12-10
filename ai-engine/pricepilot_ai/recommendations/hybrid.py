"""Adaptive hybrid recommendation engine blending content, collaborative, and deal signals."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from pricepilot_ai.recommendations.collaborative import ItemCollaborativeModel
from pricepilot_ai.recommendations.content_based import recommend_content_based
from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.recommendations.user_profiles import UserPreferenceProfile


@dataclass(frozen=True, slots=True)
class HybridRecommendation:
    """Blended recommendation with component score breakdown."""

    product_id: str
    slug: str
    title: str
    price: Decimal
    hybrid_score: float
    content_score: float
    collaborative_score: float
    deal_score: float
    strategy: str
    reason: str


def recommend_hybrid(
    candidates: Sequence[CandidateProduct],
    *,
    user_id: str | None = None,
    profile: UserPreferenceProfile | None = None,
    collab_model: ItemCollaborativeModel | None = None,
    max_budget: Decimal | None = None,
    exclude_interacted: bool = True,
    limit: int = 5,
) -> list[HybridRecommendation]:
    """Blend content-based, collaborative, and deal/popularity scores adaptively."""
    if not candidates:
        return []

    content_recs = recommend_content_based(
        candidates,
        profile=profile,
        max_budget=max_budget,
        exclude_interacted=exclude_interacted,
        limit=len(candidates),
    )
    content_by_id = {r.product_id: r for r in content_recs}

    collab_by_id: dict[str, tuple[float, str]] = {}
    if collab_model is not None and user_id:
        collab_recs = collab_model.recommend_for_user(
            user_id,
            [c.product_id for c in candidates],
            exclude_interacted=exclude_interacted,
            limit=len(candidates),
        )
        collab_by_id = {r.product_id: (r.score, r.reason) for r in collab_recs}

    has_rich_history = profile is not None and profile.interaction_count >= 3
    if has_rich_history and collab_by_id:
        w_content, w_collab, w_deal = 0.40, 0.40, 0.20
        strategy = "hybrid_personalized"
    elif collab_by_id:
        w_content, w_collab, w_deal = 0.45, 0.25, 0.30
        strategy = "hybrid_warm"
    else:
        w_content, w_collab, w_deal = 0.60, 0.00, 0.40
        strategy = "hybrid_content_deal"

    dismissed = profile.dismissed_product_ids if profile else frozenset()
    interacted = (
        profile.interacted_product_ids
        if (profile and exclude_interacted)
        else frozenset()
    )

    blended: list[HybridRecommendation] = []
    for candidate in candidates:
        pid = candidate.product_id
        if pid in dismissed or pid in interacted:
            continue
        if max_budget is not None and candidate.price > max_budget:
            continue

        c_rec = content_by_id.get(pid)
        c_score = c_rec.score if c_rec else 0.0
        col_score, col_reason = collab_by_id.get(pid, (0.0, ""))
        deal_score = min(
            1.0,
            0.6 * min(1.0, max(0.0, candidate.discount_percent / 40.0))
            + 0.4 * min(1.0, max(0.0, candidate.popularity_score)),
        )

        final_score = w_content * c_score + w_collab * col_score + w_deal * deal_score
        reason = c_rec.reason if c_rec else (col_reason or f"{candidate.title} is a top value.")
        if col_score >= 0.4 and col_reason:
            reason = f"{reason} {col_reason}"

        blended.append(
            HybridRecommendation(
                product_id=pid,
                slug=candidate.slug,
                title=candidate.title,
                price=candidate.price,
                hybrid_score=round(min(1.0, final_score), 4),
                content_score=round(c_score, 4),
                collaborative_score=round(col_score, 4),
                deal_score=round(deal_score, 4),
                strategy=strategy,
                reason=reason.strip(),
            )
        )

    blended.sort(key=lambda r: (-r.hybrid_score, r.price))
    return blended[:limit]
