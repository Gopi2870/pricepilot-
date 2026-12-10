"""Subscription lifecycle state machine and DB persistence."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.commerce import Payment, Subscription
from app.models.user import User


class LifecycleTransitionError(Exception):
    """Raised when an invalid subscription state transition is requested."""


VALID_TRANSITIONS: dict[str, set[str]] = {
    "trialing": {"active", "past_due", "canceled"},
    "active": {"active", "past_due", "canceled"},
    "past_due": {"active", "canceled", "expired"},
    "canceled": {"active", "expired"},
    "expired": {"active", "trialing"},
}


def _assert_transition(current_status: str, target_status: str) -> None:
    allowed = VALID_TRANSITIONS.get(current_status, set())
    if target_status not in allowed:
        raise LifecycleTransitionError(
            f"Cannot transition subscription from '{current_status}' to '{target_status}'."
        )


class SubscriptionLifecycleService:
    """Manages trial, activation, renewal, past-due, and cancellation transitions."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def start_trial(
        self,
        user: User,
        *,
        plan_tier: str = "pro",
        trial_days: int = 7,
    ) -> Subscription:
        """Create a trialing subscription for a user."""
        now = datetime.now(UTC)
        sub = Subscription(
            user_id=user.id,
            plan_tier=plan_tier,
            status="trialing",
            current_period_start=now,
            current_period_end=now + timedelta(days=trial_days),
        )
        self._session.add(sub)
        await self._session.flush()
        return sub

    async def activate_or_renew(
        self,
        subscription: Subscription,
        *,
        plan_tier: str = "pro",
        amount: Decimal,
        period_days: int = 30,
        provider_payment_id: str | None = None,
    ) -> tuple[Subscription, Payment]:
        """Activate or renew a subscription and record the settled Payment."""
        _assert_transition(subscription.status, "active")
        now = datetime.now(UTC)
        subscription.plan_tier = plan_tier
        subscription.status = "active"
        subscription.current_period_start = now
        subscription.current_period_end = now + timedelta(days=period_days)

        payment = Payment(
            subscription_id=subscription.id,
            amount=amount.quantize(Decimal("0.01")),
            currency="USD",
            status="succeeded",
            provider_payment_id=provider_payment_id,
            paid_at=now,
        )
        self._session.add(payment)
        await self._session.flush()
        return subscription, payment

    async def mark_past_due(self, subscription: Subscription) -> Subscription:
        """Transition an active or trialing subscription to past_due after failed renewal."""
        _assert_transition(subscription.status, "past_due")
        subscription.status = "past_due"
        await self._session.flush()
        return subscription

    async def cancel_subscription(
        self,
        subscription: Subscription,
        *,
        immediate: bool = False,
    ) -> Subscription:
        """Cancel a subscription, optionally expiring it immediately."""
        _assert_transition(subscription.status, "canceled")
        subscription.status = "canceled"
        if immediate:
            subscription.plan_tier = "free"
            subscription.current_period_end = datetime.now(UTC)
        await self._session.flush()
        return subscription
