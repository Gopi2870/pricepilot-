"""Personalized Maximal Marginal Relevance (MMR) re-ranking and factor attribution."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from pricepilot_ai.recommendations.embeddings import (
    build_product_embedding_index,
    cosine_similarity_vectors,
)
from pricepilot_ai.recommendations.hybrid import HybridRecommendation
from pricepilot_ai.recommendations.recommender import CandidateProduct


@dataclass(frozen=True, slots=True)
class RerankedRecommendation:
    """Re-ranked recommendation with MMR diversity score and factor breakdown."""

    recommendation: HybridRecommendation
    mmr_score: float
    rank: int
    diversity_penalty: float
    factor_contributions: dict[str, float] = field(default_factory=dict)


def rerank_with_mmr(
    recommendations: Sequence[HybridRecommendation],
    candidates: Sequence[CandidateProduct],
    *,
    lambda_relevance: float = 0.72,
    limit: int = 5,
) -> list[RerankedRecommendation]:
    """Re-rank hybrid recommendations using Maximal Marginal Relevance for diversity."""
    if not recommendations:
        return []

    index = build_product_embedding_index(candidates)
    id_to_pos = {pid: idx for idx, pid in enumerate(index.product_ids)}

    remaining = list(recommendations)
    selected: list[RerankedRecommendation] = []
    selected_positions: list[int] = []

    while remaining and len(selected) < limit:
        best_idx = 0
        best_mmr = -1e9
        best_penalty = 0.0

        for idx, rec in enumerate(remaining):
            pos = id_to_pos.get(rec.product_id)
            if not selected_positions or pos is None:
                max_sim = 0.0
            else:
                max_sim = max(
                    cosine_similarity_vectors(index.vectors[pos], index.vectors[sel_pos])
                    for sel_pos in selected_positions
                )
            penalty = (1.0 - lambda_relevance) * max(0.0, max_sim)
            mmr = lambda_relevance * rec.hybrid_score - penalty
            if mmr > best_mmr:
                best_mmr = mmr
                best_idx = idx
                best_penalty = penalty

        chosen = remaining.pop(best_idx)
        chosen_pos = id_to_pos.get(chosen.product_id)
        if chosen_pos is not None:
            selected_positions.append(chosen_pos)

        selected.append(
            RerankedRecommendation(
                recommendation=chosen,
                mmr_score=round(best_mmr, 4),
                rank=len(selected) + 1,
                diversity_penalty=round(best_penalty, 4),
                factor_contributions={
                    "content": chosen.content_score,
                    "collaborative": chosen.collaborative_score,
                    "deal": chosen.deal_score,
                    "diversity_penalty": round(best_penalty, 4),
                },
            )
        )

    return selected
