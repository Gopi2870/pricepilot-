"""Tests for Phase 17 PR #44: catalog search and spec-filter integration."""

from decimal import Decimal

from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.shopping_agent.budget_parser import extract_budget_constraints
from pricepilot_ai.shopping_agent.catalog_retriever import retrieve_matching_candidates
from pricepilot_ai.shopping_agent.nlu import analyze_shopping_message


def _sample_catalog() -> list[CandidateProduct]:
    return [
        CandidateProduct(
            product_id="1",
            slug="sony-wh-1000xm5",
            title="Sony WH-1000XM5 Wireless Noise Cancelling Headphones",
            brand="Sony",
            category="Headphones",
            price=Decimal("328.00"),
            discount_percent=18.0,
            popularity_score=0.95,
            specs={"anc": "Yes", "battery": "30h", "connectivity": "wireless"},
        ),
        CandidateProduct(
            product_id="2",
            slug="anker-q45",
            title="Anker Soundcore Space Q45 Wireless Headphones",
            brand="Anker",
            category="Headphones",
            price=Decimal("149.00"),
            discount_percent=20.0,
            popularity_score=0.80,
            specs={"anc": "noise cancelling", "battery": "50h"},
        ),
        CandidateProduct(
            product_id="3",
            slug="dell-xps-15",
            title="Dell XPS 15 OLED Laptop",
            brand="Dell",
            category="Laptops",
            price=Decimal("1499.00"),
            discount_percent=10.0,
            popularity_score=0.88,
            specs={"display": "OLED", "ram": "16GB"},
        ),
    ]


def test_retrieve_matching_candidates_filters_by_budget_and_ranks_brand() -> None:
    catalog = _sample_catalog()
    query = "Find Sony wireless noise cancelling headphones under $350"
    nlu = analyze_shopping_message(query)
    budget = extract_budget_constraints(query)

    result = retrieve_matching_candidates(catalog, nlu, budget, limit=3)
    assert result.strict_count == 2
    assert result.used_flex_budget is False
    assert result.matches[0].slug == "sony-wh-1000xm5"
    assert "wireless" in result.matched_attributes["sony-wh-1000xm5"]


def test_retrieve_matching_candidates_uses_flex_budget_when_strict_empty() -> None:
    catalog = _sample_catalog()
    query = "Sony headphones between $200 and $315"
    nlu = analyze_shopping_message(query)
    budget = extract_budget_constraints(query)

    result = retrieve_matching_candidates(catalog, nlu, budget, limit=3)
    assert result.used_flex_budget is True
    assert any(m.slug == "sony-wh-1000xm5" for m in result.matches)
