"""Tests for Phase 17 PR #42: natural-language understanding and intent parsing."""

from pricepilot_ai.shopping_agent.nlu import analyze_shopping_message


def test_nlu_extracts_intent_brand_category_and_attributes() -> None:
    analysis = analyze_shopping_message(
        "Compare Sony vs Bose wireless noise cancelling headphones under $350"
    )
    assert analysis.primary_intent == "compare"
    assert "headphones" in analysis.categories
    assert analysis.brands == ["Sony", "Bose"]
    assert "wireless" in analysis.attributes
    assert "noise cancelling" in analysis.attributes


def test_nlu_detects_buy_timing_and_follow_up_signals() -> None:
    timing = analyze_shopping_message("Should I buy now or wait for a price drop on this MacBook?")
    assert timing.primary_intent == "buy_timing"
    assert "Apple" in timing.brands
    assert "laptops" in timing.categories
    assert timing.urgency == "research"

    followup = analyze_shopping_message("What about cheaper ones?")
    assert followup.is_follow_up is True
    assert followup.primary_intent == "follow_up"
