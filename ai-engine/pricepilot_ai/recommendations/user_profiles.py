"""User preference profiling from wishlists, price alerts, reviews, and browsing events."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

_EVENT_WEIGHTS: dict[str, float] = {
    "view": 0.4,
    "click": 0.8,
    "wishlist": 1.6,
    "alert": 1.8,
    "purchase": 2.5,
    "dismiss": -1.0,
}


@dataclass(frozen=True, slots=True)
class UserInteractionEvent:
    """Single user interaction signal linked to a catalog product."""

    user_id: str
    product_id: str
    category: str
    brand: str
    price: Decimal
    event_type: str  # view | click | wishlist | alert | purchase | dismiss
    rating: float | None = None


@dataclass(frozen=True, slots=True)
class UserPreferenceProfile:
    """Normalized user affinity weights across categories, brands, and price bands."""

    user_id: str
    category_affinities: dict[str, float] = field(default_factory=dict)
    brand_affinities: dict[str, float] = field(default_factory=dict)
    preferred_price_median: Decimal | None = None
    price_sensitivity: float = 0.5  # 0.0 (price-insensitive) .. 1.0 (bargain-focused)
    interacted_product_ids: frozenset[str] = frozenset()
    dismissed_product_ids: frozenset[str] = frozenset()
    interaction_count: int = 0


def _normalize_weights(raw: dict[str, float]) -> dict[str, float]:
    positive = {k: v for k, v in raw.items() if v > 0}
    if not positive:
        return {}
    peak = max(positive.values())
    return {k: round(v / peak, 4) for k, v in sorted(positive.items())}


def build_user_preference_profile(
    user_id: str,
    events: Sequence[UserInteractionEvent],
) -> UserPreferenceProfile:
    """Aggregate user interactions into normalized category/brand affinities and price bounds."""
    user_events = [e for e in events if e.user_id == user_id]
    if not user_events:
        return UserPreferenceProfile(user_id=user_id)

    cat_scores: dict[str, float] = defaultdict(float)
    brand_scores: dict[str, float] = defaultdict(float)
    positive_prices: list[float] = []
    interacted: set[str] = set()
    dismissed: set[str] = set()
    alert_or_wishlist_count = 0

    for event in user_events:
        weight = _EVENT_WEIGHTS.get(event.event_type, 0.5)
        if event.rating is not None:
            # 5-star review boosts affinity; <=2-star dampens
            weight += (event.rating - 3.0) * 0.4

        if event.category:
            cat_scores[event.category.lower()] += weight
        if event.brand:
            brand_scores[event.brand.lower()] += weight

        if event.event_type == "dismiss":
            dismissed.add(event.product_id)
        else:
            interacted.add(event.product_id)
            if event.price > 0:
                positive_prices.append(float(event.price))
            if event.event_type in {"alert", "wishlist"}:
                alert_or_wishlist_count += 1

    median_price: Decimal | None = None
    if positive_prices:
        sorted_prices = sorted(positive_prices)
        mid = len(sorted_prices) // 2
        median_val = (
            sorted_prices[mid]
            if len(sorted_prices) % 2 == 1
            else (sorted_prices[mid - 1] + sorted_prices[mid]) / 2.0
        )
        median_price = Decimal(str(round(median_val, 2)))

    sensitivity = min(1.0, 0.4 + 0.5 * (alert_or_wishlist_count / max(1, len(user_events))))

    return UserPreferenceProfile(
        user_id=user_id,
        category_affinities=_normalize_weights(cat_scores),
        brand_affinities=_normalize_weights(brand_scores),
        preferred_price_median=median_price,
        price_sensitivity=round(sensitivity, 4),
        interacted_product_ids=frozenset(interacted),
        dismissed_product_ids=frozenset(dismissed),
        interaction_count=len(user_events),
    )
