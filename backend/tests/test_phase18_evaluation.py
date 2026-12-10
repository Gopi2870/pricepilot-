"""Tests for Phase 18 PR #59: offline recommendation evaluation metrics."""

from pricepilot_ai.recommendations.evaluation import (
    evaluate_ranking_for_user,
    evaluate_recommender_offline,
)


def test_evaluate_ranking_for_user_exact_metrics() -> None:
    # Hit at rank 1 and rank 3 out of 4 recommended, with 2 total relevant
    metrics = evaluate_ranking_for_user(
        ["p1", "p2", "p3", "p4"],
        {"p1", "p3"},
        k=4,
    )
    assert metrics.precision_at_k == 0.5
    assert metrics.recall_at_k == 1.0
    assert metrics.mrr == 1.0
    assert metrics.hit_rate == 1.0
    assert 0.8 < metrics.ndcg_at_k < 1.0


def test_evaluate_recommender_offline_aggregates_users_and_coverage() -> None:
    preds = {
        "u1": ["p1", "p2", "p3"],
        "u2": ["p4", "p5", "p6"],
    }
    truth = {
        "u1": {"p2"},
        "u2": {"p9"},
    }
    report = evaluate_recommender_offline(preds, truth, total_catalog_size=10, k=3)
    assert report.users_evaluated == 2
    assert report.hit_rate == 0.5
    assert report.mean_mrr == 0.25
    assert report.catalog_coverage == 0.6
