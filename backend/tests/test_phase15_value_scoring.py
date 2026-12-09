"""Unit tests for Phase 15 best-value scoring."""

from __future__ import annotations

from decimal import Decimal

from pricepilot_ai.product_intelligence import compute_value_score


def test_compute_value_score_ranks_historical_low_excellent() -> None:
    great = compute_value_score(
        current_price=Decimal("299.00"),
        historical_low=Decimal("299.00"),
        historical_median=Decimal("360.00"),
        store_trust_score=4.8,
        average_rating=4.7,
    )
    assert great.overall_score >= 85
    assert great.tier == "excellent"

    overpriced = compute_value_score(
        current_price=Decimal("440.00"),
        historical_low=Decimal("299.00"),
        historical_median=Decimal("350.00"),
        store_trust_score=3.5,
        average_rating=3.5,
    )
    assert overpriced.overall_score < 45
    assert overpriced.tier == "poor"
