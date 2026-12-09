"""Unit tests for Phase 15 price trend analysis."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.product_intelligence import analyze_price_trend


def test_analyze_price_trend_detects_falling_and_insufficient_history() -> None:
    empty = analyze_price_trend([])
    assert empty.direction == "insufficient_data"

    now = datetime.now(UTC)
    falling_history = [
        PricePoint(observed_at=now - timedelta(days=21 - i * 3), price=400.0 - i * 10.0)
        for i in range(8)
    ]
    trend = analyze_price_trend(falling_history)
    assert trend.direction == "falling"
    assert trend.slope_per_observation < 0
    assert trend.support_low == Decimal("330.00")
    assert trend.resistance_high == Decimal("400.00")
    assert trend.ma_7d is not None and trend.ma_30d is not None
    assert trend.ma_7d < trend.ma_30d
