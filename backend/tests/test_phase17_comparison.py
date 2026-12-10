"""Tests for Phase 17 PR #45: conversational product comparison reasoning."""

from decimal import Decimal

from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.shopping_agent.comparison_reasoner import compare_candidates_with_reasoning


def test_compare_candidates_highlights_cheapest_discount_and_spec_differences() -> None:
    sony = CandidateProduct(
        product_id="1",
        slug="sony-wh-1000xm5",
        title="Sony WH-1000XM5",
        brand="Sony",
        category="Headphones",
        price=Decimal("328.00"),
        discount_percent=18.0,
        popularity_score=0.92,
        specs={"battery_hours": "30h", "weight_g": "250g"},
    )
    anker = CandidateProduct(
        product_id="2",
        slug="anker-q45",
        title="Anker Space Q45",
        brand="Anker",
        category="Headphones",
        price=Decimal("149.00"),
        discount_percent=25.0,
        popularity_score=0.80,
        specs={"battery_hours": "50h", "weight_g": "292g"},
    )

    narrative = compare_candidates_with_reasoning([sony, anker])
    assert narrative.cheapest_slug == "anker-q45"
    assert narrative.best_discount_slug == "anker-q45"
    assert narrative.price_spread == Decimal("179.00")
    assert "battery_hours" in narrative.differing_specs
    assert len(narrative.tradeoff_bullets) >= 2
    assert "Anker Space Q45" in narrative.summary


def test_compare_candidates_handles_single_product() -> None:
    only = CandidateProduct(
        product_id="1",
        slug="sony-wh-1000xm5",
        title="Sony WH-1000XM5",
        brand="Sony",
        category="Headphones",
        price=Decimal("328.00"),
        discount_percent=10.0,
        popularity_score=0.9,
        specs={},
    )
    narrative = compare_candidates_with_reasoning([only])
    assert narrative.cheapest_slug == "sony-wh-1000xm5"
    assert narrative.price_spread == Decimal("0.00")
