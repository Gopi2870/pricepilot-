"""Tests for Phase 18 PR #56: budget and bundle optimization."""

from decimal import Decimal

from pricepilot_ai.recommendations.budget_optimizer import optimize_budget_bundle
from pricepilot_ai.recommendations.hybrid import HybridRecommendation


def _rec(pid: str, price: str, score: float) -> HybridRecommendation:
    return HybridRecommendation(
        product_id=pid,
        slug=f"slug-{pid}",
        title=f"Product {pid}",
        price=Decimal(price),
        hybrid_score=score,
        content_score=score,
        collaborative_score=0.0,
        deal_score=0.5,
        strategy="hybrid",
        reason="Test item",
    )


def test_optimize_budget_bundle_maximizes_utility_under_cap() -> None:
    recs = [
        _rec("a", "300.00", 0.80),
        _rec("b", "250.00", 0.70),
        _rec("c", "200.00", 0.65),
        _rec("d", "480.00", 0.90),
    ]
    # Budget 500: picking a + c gives 1.45 utility ($500) vs b + c (1.35) or d alone (0.90)
    bundle = optimize_budget_bundle(recs, Decimal("500.00"), max_items=3)
    selected_ids = {r.product_id for r in bundle.selected_items}
    assert selected_ids == {"a", "c"}
    assert bundle.total_cost == Decimal("500.00")
    assert bundle.remaining_budget == Decimal("0.00")


def test_optimize_budget_bundle_one_per_category() -> None:
    recs = [
        _rec("h1", "200.00", 0.95),
        _rec("h2", "150.00", 0.85),
        _rec("m1", "250.00", 0.80),
    ]
    cats = {"h1": "Headphones", "h2": "Headphones", "m1": "Monitors"}
    bundle = optimize_budget_bundle(
        recs,
        Decimal("500.00"),
        max_items=2,
        one_per_category=True,
        category_by_id=cats,
    )
    selected_ids = {r.product_id for r in bundle.selected_items}
    assert len(selected_ids) == 2
    assert "m1" in selected_ids
