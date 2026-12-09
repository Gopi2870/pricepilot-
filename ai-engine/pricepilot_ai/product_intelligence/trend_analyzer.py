"""Historical price trend analysis: moving averages, volatility, slope, and support/resistance."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

import numpy as np

from pricepilot_ai.forecasting.forecaster import PricePoint


@dataclass(frozen=True, slots=True)
class PriceTrendSummary:
    """Statistical summary of historical price movements."""

    direction: str
    ma_7d: Decimal | None
    ma_30d: Decimal | None
    ma_90d: Decimal | None
    volatility_percent: float
    slope_per_observation: float
    support_low: Decimal | None
    resistance_high: Decimal | None
    summary: str


def _window_mean(ordered: list[PricePoint], days: int) -> Decimal | None:
    if not ordered:
        return None
    latest = ordered[-1].observed_at
    cutoff = latest - timedelta(days=days)
    vals = [p.price for p in ordered if p.observed_at >= cutoff]
    if not vals:
        vals = [ordered[-1].price]
    return Decimal(str(round(float(np.mean(vals)), 2))).quantize(Decimal("0.01"))


def analyze_price_trend(history: list[PricePoint]) -> PriceTrendSummary:
    """Compute moving averages, volatility, linear slope, and trend direction."""
    if not history:
        return PriceTrendSummary(
            direction="insufficient_data",
            ma_7d=None,
            ma_30d=None,
            ma_90d=None,
            volatility_percent=0.0,
            slope_per_observation=0.0,
            support_low=None,
            resistance_high=None,
            summary="We haven't collected enough price history for trend analysis yet.",
        )

    ordered = sorted(history, key=lambda p: p.observed_at)
    prices = np.array([p.price for p in ordered], dtype=float)
    mean_price = float(np.mean(prices))
    std_price = float(np.std(prices))
    volatility_pct = round((std_price / max(mean_price, 0.01)) * 100.0, 2)

    if len(prices) >= 2:
        x = np.arange(len(prices), dtype=float)
        slope = float(np.polyfit(x, prices, 1)[0])
    else:
        slope = 0.0

    rel_slope = slope / max(mean_price, 0.01)
    if rel_slope <= -0.01:
        direction = "falling"
        summary = "Prices have been trending downward recently."
    elif rel_slope >= 0.01:
        direction = "rising"
        summary = "Prices have been edging upward compared with earlier observations."
    else:
        direction = "stable"
        summary = "Prices have remained relatively steady across recent observations."

    return PriceTrendSummary(
        direction=direction,
        ma_7d=_window_mean(ordered, 7),
        ma_30d=_window_mean(ordered, 30),
        ma_90d=_window_mean(ordered, 90),
        volatility_percent=volatility_pct,
        slope_per_observation=round(slope, 4),
        support_low=Decimal(str(round(float(np.min(prices)), 2))).quantize(Decimal("0.01")),
        resistance_high=Decimal(str(round(float(np.max(prices)), 2))).quantize(Decimal("0.01")),
        summary=summary,
    )
