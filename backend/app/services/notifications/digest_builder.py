"""Weekly price-drop and wishlist savings digest builder."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class TrackedDigestItem:
    """Single tracked wishlist or alert item summarized in a weekly digest."""

    product_title: str
    product_slug: str
    previous_price: Decimal
    current_price: Decimal
    target_price: Decimal | None = None
    store_name: str = "Best Available Store"


@dataclass(frozen=True)
class WeeklyDigest:
    """Humanized weekly savings digest ready for email or in-app delivery."""

    user_name: str
    generated_at: datetime
    subject: str
    headline: str
    total_potential_savings: Decimal
    price_drop_count: int
    target_hits_count: int
    highlights: list[str] = field(default_factory=list)


class WeeklyDigestBuilder:
    """Builds clear, humanized weekly summaries from tracked product price changes."""

    @staticmethod
    def _quantize(value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def build(
        self,
        *,
        user_name: str,
        items: list[TrackedDigestItem],
        now: datetime | None = None,
    ) -> WeeklyDigest:
        """Compile price drops and target-price hits into a weekly summary."""
        ref_now = now or datetime.now(UTC)
        first_name = user_name.strip().split(" ")[0] if user_name.strip() else "there"

        if not items:
            return WeeklyDigest(
                user_name=user_name,
                generated_at=ref_now,
                subject="Your PricePilot weekly update",
                headline=(
                    f"Hi {first_name}, you aren't tracking any products yet. "
                    "Add items to your wishlist to start watching prices."
                ),
                total_potential_savings=Decimal("0.00"),
                price_drop_count=0,
                target_hits_count=0,
                highlights=[],
            )

        drops: list[tuple[Decimal, TrackedDigestItem]] = []
        target_hits = 0
        total_savings = Decimal("0.00")

        for item in items:
            if item.current_price < item.previous_price:
                saved = self._quantize(item.previous_price - item.current_price)
                drops.append((saved, item))
                total_savings = self._quantize(total_savings + saved)
            if item.target_price is not None and item.current_price <= item.target_price:
                target_hits += 1

        drops.sort(key=lambda pair: pair[0], reverse=True)
        highlights = [
            (
                f"{item.product_title} dropped by ${saved:.2f} "
                f"(now ${item.current_price:.2f} at {item.store_name})"
            )
            for saved, item in drops[:5]
        ]

        if not drops:
            subject = "Your weekly PricePilot watch: prices held steady"
            headline = (
                f"Hi {first_name}, none of your {len(items)} tracked items dropped this week. "
                "We'll keep watching and message you as soon as prices dip."
            )
        else:
            subject = (
                f"{len(drops)} price drop(s) on your watchlist — save up to ${total_savings:.2f}"
            )
            headline = (
                f"Hi {first_name}, {len(drops)} item(s) you're watching dropped in price this week"
                + (f", including {target_hits} target-price match(es)." if target_hits else ".")
            )

        return WeeklyDigest(
            user_name=user_name,
            generated_at=ref_now,
            subject=subject,
            headline=headline,
            total_potential_savings=total_savings,
            price_drop_count=len(drops),
            target_hits_count=target_hits,
            highlights=highlights,
        )
