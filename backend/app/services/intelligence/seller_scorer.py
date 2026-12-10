"""Seller reputation, fulfillment reliability, and return-policy scoring."""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SellerMetrics:
    """Observed marketplace seller quality and fulfillment signals."""

    seller_name: str
    rating: float
    review_count: int
    on_time_fulfillment_rate: float = 0.95
    return_window_days: int = 30
    is_authorized_reseller: bool = False
    dispute_rate: float = 0.01


@dataclass(frozen=True)
class SellerTrustReport:
    """Computed trust score, tier, and shopper-facing summary for a seller."""

    seller_name: str
    trust_score: float
    tier: str
    flags: list[str] = field(default_factory=list)
    summary: str = ""


class SellerReputationScorer:
    """Scores marketplace sellers across rating, volume, fulfillment, and returns."""

    def score(self, metrics: SellerMetrics) -> SellerTrustReport:
        """Compute a normalized [0.0, 1.0] trust score and classification tier."""
        flags: list[str] = []

        rating_norm = max(0.0, min(1.0, metrics.rating / 5.0))
        volume_norm = min(1.0, math.log10(max(1, metrics.review_count) + 1) / 3.0)
        fulfillment_norm = max(0.0, min(1.0, metrics.on_time_fulfillment_rate))
        return_norm = min(1.0, max(0.0, metrics.return_window_days / 30.0))

        base_score = (
            0.35 * rating_norm
            + 0.15 * volume_norm
            + 0.30 * fulfillment_norm
            + 0.10 * return_norm
            + (0.10 if metrics.is_authorized_reseller else 0.0)
        )

        if metrics.review_count < 20:
            flags.append("low_review_volume")
        if metrics.on_time_fulfillment_rate < 0.88:
            flags.append("slow_fulfillment")
        if metrics.return_window_days < 14:
            flags.append("short_return_window")
        if metrics.dispute_rate > 0.04:
            flags.append("elevated_dispute_rate")
            base_score = max(0.0, base_score - min(0.25, metrics.dispute_rate * 2.0))

        final_score = round(max(0.0, min(1.0, base_score)), 3)
        if final_score >= 0.80 and "elevated_dispute_rate" not in flags:
            tier = "verified_partner"
            summary = f"{metrics.seller_name} has strong fulfillment and customer feedback."
        elif final_score >= 0.62:
            tier = "reliable"
            summary = f"{metrics.seller_name} is generally reliable with standard terms."
        else:
            tier = "caution"
            summary = (
                f"Review {metrics.seller_name}'s return policy and feedback before ordering."
            )

        return SellerTrustReport(
            seller_name=metrics.seller_name,
            trust_score=final_score,
            tier=tier,
            flags=flags,
            summary=summary,
        )
