"""Tests for Phase 17 PR #48: explainable recommendations and citations."""

from decimal import Decimal

from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.shopping_agent.budget_parser import extract_budget_constraints
from pricepilot_ai.shopping_agent.explainer import (
    build_explainable_citations,
    suggest_follow_up_prompts,
)
from pricepilot_ai.shopping_agent.nlu import analyze_shopping_message


def test_build_explainable_citations_and_follow_up_prompts() -> None:
    query = "Find Sony wireless headphones under $350"
    nlu = analyze_shopping_message(query)
    budget = extract_budget_constraints(query)

    candidates = [
        CandidateProduct(
            product_id="1",
            slug="sony-wh-1000xm5",
            title="Sony WH-1000XM5",
            brand="Sony",
            category="Headphones",
            price=Decimal("328.00"),
            discount_percent=18.0,
            popularity_score=0.95,
            specs={"connectivity": "wireless"},
        ),
        CandidateProduct(
            product_id="2",
            slug="anker-q45",
            title="Anker Space Q45",
            brand="Anker",
            category="Headphones",
            price=Decimal("149.00"),
            discount_percent=20.0,
            popularity_score=0.80,
            specs={"connectivity": "wireless"},
        ),
    ]

    explained = build_explainable_citations(
        candidates,
        nlu=nlu,
        budget=budget,
        store_names={"sony-wh-1000xm5": "BestBuy"},
        matched_attributes={"sony-wh-1000xm5": ["wireless"]},
    )
    assert len(explained) == 2
    assert explained[0].citation.store_name == "BestBuy"
    assert "within your $350.00 budget" in explained[0].reasons
    assert "Sony preference" in explained[0].summary_line

    prompts = suggest_follow_up_prompts(nlu, candidates)
    assert "Compare the top two options" in prompts
    assert "Show cheaper alternatives" in prompts
