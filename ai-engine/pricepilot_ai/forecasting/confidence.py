"""Prediction confidence calibration, conformal intervals, and buy-timing advice."""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class ConfidenceAssessment:
    """Calibrated uncertainty bounds and humanized purchase timing advice."""

    confidence_score: float
    lower_bound: Decimal
    upper_bound: Decimal
    interval_width_pct: float
    recommendation_action: str
    explanation: str
    risk_level: str


def calibrate_confidence_and_advice(
    current_price: float,
    predicted_price: float,
    *,
    horizon_days: int,
    history_count: int,
    ensemble_std: float,
    residual_mae: float | None = None,
    coverage_ratio: float = 1.0,
) -> ConfidenceAssessment:
    """Compute calibrated confidence intervals and actionable buy/wait guidance."""
    safe_current = max(0.01, float(current_price))
    safe_pred = max(0.01, float(predicted_price))

    horizon_scale = math.sqrt(max(1, horizon_days) / 7.0)
    base_error = max(
        float(ensemble_std),
        float(residual_mae) if residual_mae is not None else 0.0,
        safe_current * 0.015,
    )
    half_width = max(0.5, 1.645 * base_error * min(2.2, horizon_scale))

    pred_dec = Decimal(str(round(safe_pred, 2)))
    half_dec = Decimal(str(round(half_width, 2)))
    lower = max(Decimal("0.01"), pred_dec - half_dec)
    upper = pred_dec + half_dec
    width_pct = round(float((upper - lower) / pred_dec) * 100.0, 2)

    density_factor = min(1.0, history_count / 30.0)
    coverage_factor = max(0.3, min(1.0, coverage_ratio))
    horizon_penalty = min(0.22, max(0, horizon_days - 7) * 0.008)
    spread_penalty = min(0.35, (half_width / safe_pred) * 1.1)

    raw_conf = (
        0.55
        + 0.30 * density_factor * coverage_factor
        + 0.10 * (1.0 - min(1.0, ensemble_std / safe_current * 5.0))
        - horizon_penalty
        - spread_penalty
    )
    confidence = round(max(0.30, min(0.96, raw_conf)), 2)

    if confidence >= 0.78:
        risk_level = "low"
    elif confidence >= 0.58:
        risk_level = "moderate"
    else:
        risk_level = "high"

    pct_change = (safe_pred - safe_current) / safe_current
    if pct_change <= -0.025 and confidence >= 0.55:
        action = "wait"
        drop_pct = round(abs(pct_change) * 100.0, 1)
        explanation = (
            f"Prices are projected to ease by about {drop_pct}% over the next "
            f"{horizon_days} days. Waiting could save you money."
        )
    elif pct_change >= 0.025:
        action = "buy_now"
        rise_pct = round(pct_change * 100.0, 1)
        explanation = (
            f"Our models expect prices to climb roughly {rise_pct}% in the next "
            f"{horizon_days} days, so buying sooner looks favorable."
        )
    else:
        action = "neutral"
        explanation = (
            f"Prices look fairly steady over the next {horizon_days} days. "
            "Set a target alert if you have a specific price in mind."
        )

    return ConfidenceAssessment(
        confidence_score=confidence,
        lower_bound=lower,
        upper_bound=upper,
        interval_width_pct=width_pct,
        recommendation_action=action,
        explanation=explanation,
        risk_level=risk_level,
    )
