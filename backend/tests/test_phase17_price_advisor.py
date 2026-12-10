"""Tests for Phase 17 PR #46: conversational price intelligence & timing advisor."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.shopping_agent.price_advisor import advise_purchase_timing


def test_advise_purchase_timing_integrates_trend_discount_and_forecast() -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    history = [
        PricePoint(observed_at=base + timedelta(days=i), price=320.0 - i * 1.5)
        for i in range(22)
    ]
    advice = advise_purchase_timing(
        "sony-wh-1000xm5",
        Decimal("285.00"),
        history,
        original_price=Decimal("349.00"),
        horizon_days=14,
    )
    assert advice.product_slug == "sony-wh-1000xm5"
    assert advice.predicted_price is not None
    assert advice.action in {"buy_now", "wait", "neutral"}
    assert "Current price is $285.00" in advice.summary


def test_advise_purchase_timing_handles_insufficient_history_gracefully() -> None:
    advice = advise_purchase_timing(
        "new-gadget",
        Decimal("199.00"),
        [],
    )
    assert advice.action == "neutral"
    assert advice.predicted_price is None
    assert "haven't collected enough price history" in advice.summary
