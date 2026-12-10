"""Tests for Phase 18 PR #57: personalized MMR re-ranking."""

from decimal import Decimal

from pricepilot_ai.recommendations.hybrid import HybridRecommendation
from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.recommendations.reranker import rerank_with_mmr


def test_rerank_with_mmr_promotes_diverse_item_over_near_duplicate() -> None:
    c1 = CandidateProduct(
        "p1",
        "sony-xm5-black",
        "Sony WH-1000XM5 Wireless Noise Cancelling Headphones Black",
        "Sony",
        "Headphones",
        Decimal("328.00"),
    )
    c2 = CandidateProduct(
        "p2",
        "sony-xm5-silver",
        "Sony WH-1000XM5 Wireless Noise Cancelling Headphones Silver",
        "Sony",
        "Headphones",
        Decimal("329.00"),
    )
    c3 = CandidateProduct(
        "p3",
        "lg-monitor-27",
        "LG UltraGear 27-inch 144Hz Gaming Monitor",
        "LG",
        "Monitors",
        Decimal("299.00"),
    )

    recs = [
        HybridRecommendation("p1", c1.slug, c1.title, c1.price, 0.90, 0.9, 0.0, 0.5, "h", "r1"),
        HybridRecommendation("p2", c2.slug, c2.title, c2.price, 0.89, 0.89, 0.0, 0.5, "h", "r2"),
        HybridRecommendation("p3", c3.slug, c3.title, c3.price, 0.85, 0.85, 0.0, 0.5, "h", "r3"),
    ]

    reranked = rerank_with_mmr(recs, [c1, c2, c3], lambda_relevance=0.55, limit=3)
    assert reranked[0].recommendation.product_id == "p1"
    # Near-duplicate p2 is penalized so diverse p3 moves to rank 2
    assert reranked[1].recommendation.product_id == "p3"
    assert reranked[1].diversity_penalty < reranked[2].diversity_penalty
    assert reranked[0].rank == 1
