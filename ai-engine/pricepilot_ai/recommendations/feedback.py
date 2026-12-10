"""Recommendation feedback collection, CTR tracking, and profile updating."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

from pricepilot_ai.recommendations.user_profiles import (
    UserInteractionEvent,
    UserPreferenceProfile,
    build_user_preference_profile,
)


@dataclass(frozen=True, slots=True)
class FeedbackSignal:
    """Explicit or implicit user feedback on a recommended product."""

    user_id: str
    product_id: str
    category: str
    brand: str
    price: Decimal
    action: str  # click | wishlist | alert | purchase | dismiss
    strategy: str = "hybrid"
    recorded_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True, slots=True)
class StrategyMetrics:
    """Aggregated engagement metrics for a recommendation strategy."""

    strategy: str
    impressions: int
    clicks: int
    conversions: int
    dismissals: int
    ctr: float
    conversion_rate: float


class FeedbackCollector:
    """In-memory feedback collector that updates user profiles and computes strategy CTR."""

    def __init__(self) -> None:
        self._events: list[UserInteractionEvent] = []
        self._impressions: dict[str, int] = defaultdict(int)
        self._clicks: dict[str, int] = defaultdict(int)
        self._conversions: dict[str, int] = defaultdict(int)
        self._dismissals: dict[str, int] = defaultdict(int)

    def record_impression(self, strategy: str, count: int = 1) -> None:
        """Record recommendation impressions served under a strategy."""
        self._impressions[strategy] += max(0, count)

    def record_signal(self, signal: FeedbackSignal) -> UserInteractionEvent:
        """Record a user feedback signal and convert it to a UserInteractionEvent."""
        if signal.action == "click":
            self._clicks[signal.strategy] += 1
        elif signal.action in {"wishlist", "alert", "purchase"}:
            self._clicks[signal.strategy] += 1
            self._conversions[signal.strategy] += 1
        elif signal.action == "dismiss":
            self._dismissals[signal.strategy] += 1

        event = UserInteractionEvent(
            user_id=signal.user_id,
            product_id=signal.product_id,
            category=signal.category,
            brand=signal.brand,
            price=signal.price,
            event_type=signal.action,
        )
        self._events.append(event)
        return event

    def get_user_events(self, user_id: str) -> list[UserInteractionEvent]:
        """Return all recorded interaction events for a user."""
        return [e for e in self._events if e.user_id == user_id]

    def update_user_profile(self, user_id: str) -> UserPreferenceProfile:
        """Recompute a user's preference profile from collected feedback events."""
        return build_user_preference_profile(user_id, self._events)

    def strategy_report(self) -> dict[str, StrategyMetrics]:
        """Compute CTR and conversion rate per recommendation strategy."""
        strategies = (
            set(self._impressions.keys())
            | set(self._clicks.keys())
            | set(self._conversions.keys())
            | set(self._dismissals.keys())
        )
        report: dict[str, StrategyMetrics] = {}
        for strat in sorted(strategies):
            imps = self._impressions.get(strat, 0)
            clicks = self._clicks.get(strat, 0)
            convs = self._conversions.get(strat, 0)
            dismiss = self._dismissals.get(strat, 0)
            denom = max(1, imps) if imps > 0 else max(1, clicks + dismiss)
            report[strat] = StrategyMetrics(
                strategy=strat,
                impressions=imps,
                clicks=clicks,
                conversions=convs,
                dismissals=dismiss,
                ctr=round(clicks / denom, 4),
                conversion_rate=round(convs / denom, 4),
            )
        return report
