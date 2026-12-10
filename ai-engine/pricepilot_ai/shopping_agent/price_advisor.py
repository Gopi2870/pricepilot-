"""Conversational purchase-timing advisor combining trend, discount, and forecast signals."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from pricepilot_ai.discount_intelligence.analyzer import analyze_discount
from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.forecasting.retraining import run_retraining_pipeline
from pricepilot_ai.product_intelligence.trend_analyzer import analyze_price_trend


@dataclass(frozen=True, slots=True)
class PriceTimingAdvice:
    """Grounded purchase-timing guidance for a single product."""

    product_slug: str
    current_price: Decimal
    action: str
    confidence_score: float
    trend_direction: str
    is_genuine_deal: bool
    genuine_score: int
    predicted_price: Decimal | None
    summary: str


def advise_purchase_timing(
    slug: str,
    current_price: Decimal,
    history: Sequence[PricePoint],
    *,
    original_price: Decimal | None = None,
    horizon_days: int = 14,
) -> PriceTimingAdvice:
    """Combine historical trend, discount genuineness, and AI forecast into advice."""
    hist_decimals = [Decimal(str(round(p.price, 2))) for p in history]
    discount_report = analyze_discount(
        current_price=current_price,
        original_price=original_price,
        historical_prices=hist_decimals,
    )
    trend = analyze_price_trend(list(history))

    if len(history) < 4:
        return PriceTimingAdvice(
            product_slug=slug,
            current_price=current_price,
            action="neutral",
            confidence_score=0.45,
            trend_direction=trend.direction,
            is_genuine_deal=discount_report.is_genuine_deal,
            genuine_score=discount_report.genuine_score,
            predicted_price=None,
            summary=(
                f"Currently priced at ${current_price}. We haven't collected enough price "
                "history yet for a high-confidence forecast, so setting a price alert is safest."
            ),
        )

    outcome = run_retraining_pipeline(history, horizon_days=horizon_days)
    predicted_price = Decimal(str(round(outcome.forecast_predictions[-1], 2)))

    parts = [
        f"Current price is ${current_price} (trend: {trend.direction}).",
        outcome.explanation,
        discount_report.verdict,
    ]
    return PriceTimingAdvice(
        product_slug=slug,
        current_price=current_price,
        action=outcome.recommendation_action,
        confidence_score=outcome.confidence_score,
        trend_direction=trend.direction,
        is_genuine_deal=discount_report.is_genuine_deal,
        genuine_score=discount_report.genuine_score,
        predicted_price=predicted_price,
        summary=" ".join(parts),
    )
