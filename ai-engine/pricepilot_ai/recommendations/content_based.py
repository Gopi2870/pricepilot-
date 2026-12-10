"""Content-based filtering using product feature embeddings and user preference profiles."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

import numpy as np

from pricepilot_ai.recommendations.embeddings import (
    build_product_embedding_index,
    cosine_similarity_vectors,
)
from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.recommendations.user_profiles import UserPreferenceProfile


@dataclass(frozen=True, slots=True)
class ContentBasedRecommendation:
    """Content-based recommendation with embedding and profile alignment scores."""

    product_id: str
    slug: str
    title: str
    price: Decimal
    score: float
    embedding_similarity: float
    profile_alignment: float
    reason: str


def recommend_content_based(
    candidates: Sequence[CandidateProduct],
    *,
    profile: UserPreferenceProfile | None = None,
    seed_product_ids: Sequence[str] | None = None,
    max_budget: Decimal | None = None,
    exclude_interacted: bool = True,
    limit: int = 5,
) -> list[ContentBasedRecommendation]:
    """Recommend products similar to seed items and aligned with user affinities."""
    if not candidates:
        return []

    index = build_product_embedding_index(candidates)
    id_to_pos = {pid: idx for idx, pid in enumerate(index.product_ids)}

    seeds = list(seed_product_ids or [])
    if not seeds and profile is not None:
        seeds = list(profile.interacted_product_ids)

    seed_vectors = [index.vectors[id_to_pos[pid]] for pid in seeds if pid in id_to_pos]
    centroid: np.ndarray | None = None
    if seed_vectors:
        raw_centroid = np.mean(seed_vectors, axis=0)
        norm = float(np.linalg.norm(raw_centroid))
        centroid = raw_centroid / norm if norm > 1e-12 else raw_centroid

    dismissed = profile.dismissed_product_ids if profile else frozenset()
    interacted = profile.interacted_product_ids if (profile and exclude_interacted) else frozenset()
    seed_set = set(seeds)

    results: list[ContentBasedRecommendation] = []
    for idx, candidate in enumerate(candidates):
        if candidate.product_id in dismissed:
            continue
        if candidate.product_id in interacted or candidate.product_id in seed_set:
            continue
        if max_budget is not None and candidate.price > max_budget:
            continue

        emb_sim = (
            max(0.0, cosine_similarity_vectors(index.vectors[idx], centroid))
            if centroid is not None
            else 0.0
        )

        cat_aff = (
            profile.category_affinities.get(candidate.category.lower(), 0.0)
            if profile
            else 0.0
        )
        brand_aff = (
            profile.brand_affinities.get(candidate.brand.lower(), 0.0)
            if profile
            else 0.0
        )
        price_fit = 0.0
        if profile and profile.preferred_price_median and profile.preferred_price_median > 0:
            diff_ratio = abs(
                float(candidate.price - profile.preferred_price_median)
            ) / float(profile.preferred_price_median)
            price_fit = max(0.0, 1.0 - min(1.0, diff_ratio))

        profile_align = min(1.0, 0.45 * cat_aff + 0.35 * brand_aff + 0.20 * price_fit)
        blended = (
            0.55 * emb_sim + 0.45 * profile_align
            if centroid is not None
            else 0.70 * profile_align + 0.30 * candidate.popularity_score
        )

        reasons: list[str] = []
        if emb_sim >= 0.35:
            reasons.append("similar to items you've viewed")
        if cat_aff >= 0.5:
            reasons.append(f"matches your interest in {candidate.category}")
        if brand_aff >= 0.5:
            reasons.append(f"from preferred brand {candidate.brand}")
        if not reasons:
            reasons.append("strong catalog feature match")

        results.append(
            ContentBasedRecommendation(
                product_id=candidate.product_id,
                slug=candidate.slug,
                title=candidate.title,
                price=candidate.price,
                score=round(blended, 4),
                embedding_similarity=round(emb_sim, 4),
                profile_alignment=round(profile_align, 4),
                reason=f"{candidate.title} is " + " and ".join(reasons) + ".",
            )
        )

    results.sort(key=lambda r: (-r.score, r.price))
    return results[:limit]
