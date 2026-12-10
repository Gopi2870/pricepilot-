"""Tests for Phase 17 PR #43: budget and discount constraint extraction."""

from decimal import Decimal

from pricepilot_ai.shopping_agent.budget_parser import extract_budget_constraints


def test_extract_budget_handles_ranges_k_suffix_and_discounts() -> None:
    ranged = extract_budget_constraints("Show laptops between $800 and $1.2k with 15% off")
    assert ranged.min_price == Decimal("800.00")
    assert ranged.max_price == Decimal("1200.00")
    assert ranged.min_discount_percent == 15.0
    assert ranged.is_strict is True


def test_extract_budget_handles_soft_targets_and_strict_caps() -> None:
    soft = extract_budget_constraints("Looking for monitors around $400")
    assert soft.target_price == Decimal("400.00")
    assert soft.max_price == Decimal("440.00")
    assert soft.is_strict is False

    strict = extract_budget_constraints("Best headphones under $250")
    assert strict.max_price == Decimal("250.00")
    assert strict.flex_max_price == Decimal("270.00")
    assert strict.is_strict is True
