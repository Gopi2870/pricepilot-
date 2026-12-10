"""Detects suspicious pre-sale price spikes and inflated list-price anchoring."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from statistics import median, pstdev


@dataclass(frozen=True)
class PricePoint:
    """Historical price observation for anomaly analysis."""

    captured_at: datetime
    price: Decimal
    list_price: Decimal | None = None


@dataclass(frozen=True)
class SpikeDetectionReport:
    """Assessment of list-price anchoring and pre-sale spike patterns."""

    suspicious: bool
    anchor_inflation_detected: bool
    pre_sale_spike_detected: bool
    median_price: Decimal | None
    volatility_cv: float
    risk_score: float
    summary: str


class PriceSpikeDetector:
    """Analyzes historical price series for artificial discount inflation."""

    def __init__(
        self,
        *,
        anchor_inflation_threshold: float = 0.25,
        pre_sale_spike_threshold: float = 0.20,
    ) -> None:
        self.anchor_inflation_threshold = anchor_inflation_threshold
        self.pre_sale_spike_threshold = pre_sale_spike_threshold

    def analyze(
        self,
        history: list[PricePoint],
        *,
        current_price: Decimal,
        claimed_list_price: Decimal | None = None,
    ) -> SpikeDetectionReport:
        """Detect fake-discount anchoring or temporary pre-sale price spikes."""
        if len(history) < 3:
            return SpikeDetectionReport(
                suspicious=False,
                anchor_inflation_detected=False,
                pre_sale_spike_detected=False,
                median_price=None,
                volatility_cv=0.0,
                risk_score=0.0,
                summary="We haven't collected enough price history for this product yet.",
            )

        ordered = sorted(history, key=lambda p: p.captured_at)
        prices = [float(p.price) for p in ordered]
        med_val = Decimal(str(median(prices))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        mean_val = sum(prices) / len(prices)
        cv = round(pstdev(prices) / mean_val, 4) if mean_val > 0 else 0.0

        anchor_inflated = False
        if claimed_list_price is not None and med_val > 0:
            inflation_ratio = float((claimed_list_price - med_val) / med_val)
            anchor_inflated = inflation_ratio > self.anchor_inflation_threshold

        # Detect a short-lived spike in the final 30% of history before returning near median
        pre_sale_spike = False
        baseline_slice = prices[: max(2, len(prices) - 2)]
        baseline_med = median(baseline_slice)
        recent_peak = max(prices[-3:])
        if baseline_med > 0:
            spike_ratio = (recent_peak - baseline_med) / baseline_med
            if spike_ratio > self.pre_sale_spike_threshold and float(current_price) <= (
                baseline_med * 1.05
            ):
                pre_sale_spike = True

        risk = 0.0
        if anchor_inflated:
            risk += 0.55
        if pre_sale_spike:
            risk += 0.45
        if cv > 0.20:
            risk = min(1.0, risk + 0.15)
        risk = round(min(1.0, risk), 3)

        suspicious = anchor_inflated or pre_sale_spike
        if anchor_inflated and pre_sale_spike:
            summary = (
                "The list price and a recent temporary spike both look inflated compared to the "
                f"typical ${med_val:.2f} street price."
            )
        elif anchor_inflated:
            summary = (
                f"The claimed list price sits well above the typical ${med_val:.2f} "
                "historical price."
            )
        elif pre_sale_spike:
            summary = (
                "The price jumped briefly right before this sale, making the markdown look larger "
                "than usual."
            )
        else:
            summary = (
                f"Pricing history looks consistent around a ${med_val:.2f} typical price."
            )

        return SpikeDetectionReport(
            suspicious=suspicious,
            anchor_inflation_detected=anchor_inflated,
            pre_sale_spike_detected=pre_sale_spike,
            median_price=med_val,
            volatility_cv=cv,
            risk_score=risk,
            summary=summary,
        )
