"""Offline ranking evaluation metrics: Precision@K, Recall@K, NDCG@K, MRR, and coverage."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RankingMetrics:
    """Single-user top-K recommendation quality metrics."""

    precision_at_k: float
    recall_at_k: float
    ndcg_at_k: float
    mrr: float
    hit_rate: float
    k: int


@dataclass(frozen=True, slots=True)
class CatalogEvaluationReport:
    """Aggregated offline evaluation metrics across all test users."""

    mean_precision_at_k: float
    mean_recall_at_k: float
    mean_ndcg_at_k: float
    mean_mrr: float
    hit_rate: float
    catalog_coverage: float
    users_evaluated: int
    k: int


def evaluate_ranking_for_user(
    recommended_ids: Sequence[str],
    relevant_ids: set[str],
    *,
    k: int = 5,
) -> RankingMetrics:
    """Compute Precision@K, Recall@K, NDCG@K, MRR, and HitRate for one user."""
    top_k = list(recommended_ids[:k])
    if k <= 0 or not top_k or not relevant_ids:
        return RankingMetrics(
            precision_at_k=0.0,
            recall_at_k=0.0,
            ndcg_at_k=0.0,
            mrr=0.0,
            hit_rate=0.0,
            k=k,
        )

    hits = [1 if pid in relevant_ids else 0 for pid in top_k]
    hit_count = sum(hits)

    precision = hit_count / k
    recall = hit_count / len(relevant_ids)
    hit_rate = 1.0 if hit_count > 0 else 0.0

    mrr = 0.0
    for idx, is_hit in enumerate(hits):
        if is_hit:
            mrr = 1.0 / (idx + 1)
            break

    dcg = sum(is_hit / math.log2(idx + 2) for idx, is_hit in enumerate(hits))
    ideal_hits = min(len(relevant_ids), k)
    idcg = sum(1.0 / math.log2(idx + 2) for idx in range(ideal_hits))
    ndcg = dcg / idcg if idcg > 0 else 0.0

    return RankingMetrics(
        precision_at_k=round(precision, 4),
        recall_at_k=round(recall, 4),
        ndcg_at_k=round(ndcg, 4),
        mrr=round(mrr, 4),
        hit_rate=hit_rate,
        k=k,
    )


def evaluate_recommender_offline(
    predictions_by_user: dict[str, Sequence[str]],
    ground_truth_by_user: dict[str, set[str]],
    *,
    total_catalog_size: int,
    k: int = 5,
) -> CatalogEvaluationReport:
    """Aggregate ranking metrics and catalog coverage across users."""
    user_metrics: list[RankingMetrics] = []
    covered_items: set[str] = set()

    for user_id, relevant in ground_truth_by_user.items():
        if not relevant:
            continue
        preds = list(predictions_by_user.get(user_id, []))
        covered_items.update(preds[:k])
        user_metrics.append(evaluate_ranking_for_user(preds, relevant, k=k))

    if not user_metrics:
        return CatalogEvaluationReport(
            mean_precision_at_k=0.0,
            mean_recall_at_k=0.0,
            mean_ndcg_at_k=0.0,
            mean_mrr=0.0,
            hit_rate=0.0,
            catalog_coverage=0.0,
            users_evaluated=0,
            k=k,
        )

    n = len(user_metrics)
    coverage = (
        len(covered_items) / total_catalog_size if total_catalog_size > 0 else 0.0
    )

    return CatalogEvaluationReport(
        mean_precision_at_k=round(sum(m.precision_at_k for m in user_metrics) / n, 4),
        mean_recall_at_k=round(sum(m.recall_at_k for m in user_metrics) / n, 4),
        mean_ndcg_at_k=round(sum(m.ndcg_at_k for m in user_metrics) / n, 4),
        mean_mrr=round(sum(m.mrr for m in user_metrics) / n, 4),
        hit_rate=round(sum(m.hit_rate for m in user_metrics) / n, 4),
        catalog_coverage=round(min(1.0, coverage), 4),
        users_evaluated=n,
        k=k,
    )
