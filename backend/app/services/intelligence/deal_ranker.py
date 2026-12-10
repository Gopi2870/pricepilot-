"""Composite deal ranking engine combining genuine savings, seller trust, and urgency."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal


@dataclass(frozen=True)
class DealCandidate:
    """Candidate deal evaluated for consumer ranking."""

    deal_id: str
    title: str
    current_price: Decimal
    typical_price: Decimal
    seller_trust_score: float = 0.85
    suspicious_spike: bool = False
    expires_at: datetime | None = None
    popularity_score: float = 0.5


@dataclass(frozen=True)
class RankedDealScore:
    """Scored and ranked deal output."""

    deal_id: str
    title: str
    composite_score: float
    discount_pct: float
    is_verified_deal: bool
    badge: str
    reason: str


class DealRankingEngine:
    """Ranks active deals while demoting suspicious price-anchor inflation."""

    def rank(
        self,
        candidates: list[DealCandidate],
        *,
        now: datetime | None = None,
    ) -> list[RankedDealScore]:
        """Filter expired deals, score candidates, and sort descending."""
        ref_now = now or datetime.now(UTC)
        results: list[RankedDealScore] = []

        for item in candidates:
            if item.expires_at is not None:
                exp = (
                    item.expires_at
                    if item.expires_at.tzinfo
                    else item.expires_at.replace(tzinfo=UTC)
                )
                if exp <= ref_now:
                    continue

            if item.typical_price > 0 and item.current_price < item.typical_price:
                discount_pct = float(
                    (item.typical_price - item.current_price) / item.typical_price
                ) * 100.0
            else:
                discount_pct = 0.0

            savings_component = min(50.0, discount_pct * 1.25)
            trust_component = max(0.0, min(1.0, item.seller_trust_score)) * 30.0
            popularity_component = max(0.0, min(1.0, item.popularity_score)) * 12.0

            urgency_bonus = 0.0
            if item.expires_at is not None:
                exp = (
                    item.expires_at
                    if item.expires_at.tzinfo
                    else item.expires_at.replace(tzinfo=UTC)
                )
                if exp - ref_now <= timedelta(hours=24):
                    urgency_bonus = 8.0

            raw_score = (
                savings_component
                + trust_component
                + popularity_component
                + urgency_bonus
            )
            if item.suspicious_spike:
                raw_score = max(0.0, raw_score - 45.0)

            composite = round(min(100.0, raw_score), 2)
            verified = (
                not item.suspicious_spike
                and discount_pct >= 10.0
                and item.seller_trust_score >= 0.70
            )

            if item.suspicious_spike:
                badge = "Price Check"
                reason = "Recent price spikes make this markdown look less genuine."
            elif verified and discount_pct >= 25.0:
                badge = "Top Verified Deal"
                reason = (
                    f"Genuine {discount_pct:.0f}% drop below typical price from a trusted seller."
                )
            elif verified:
                badge = "Verified Deal"
                reason = f"Solid {discount_pct:.0f}% savings backed by steady price history."
            else:
                badge = "Standard Offer"
                reason = "Modest savings compared to historical pricing."

            results.append(
                RankedDealScore(
                    deal_id=item.deal_id,
                    title=item.title,
                    composite_score=composite,
                    discount_pct=round(discount_pct, 1),
                    is_verified_deal=verified,
                    badge=badge,
                    reason=reason,
                )
            )

        results.sort(key=lambda r: r.composite_score, reverse=True)
        return results
