"""Payment provider abstraction and Stripe-compatible test-environment adapter."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CheckoutSession:
    """Checkout session created by a payment provider."""

    session_id: str
    provider: str
    checkout_url: str
    amount: Decimal
    currency: str
    status: str
    is_test_mode: bool
    idempotency_key: str


@dataclass(frozen=True, slots=True)
class RefundResult:
    """Result of issuing a full or partial refund."""

    refund_id: str
    payment_id: str
    amount: Decimal
    status: str


class PaymentProvider(Protocol):
    """Protocol implemented by live or test payment gateway adapters."""

    def create_checkout_session(
        self,
        *,
        user_id: str,
        plan_tier: str,
        amount: Decimal,
        currency: str = "USD",
        idempotency_key: str | None = None,
    ) -> CheckoutSession:
        """Initialize a checkout session for a subscription upgrade."""

    def refund_payment(
        self,
        *,
        payment_id: str,
        amount: Decimal,
        reason: str = "requested_by_customer",
    ) -> RefundResult:
        """Issue a refund for a settled payment."""


class StripeTestPaymentProvider:
    """Test-mode Stripe-compatible payment adapter with idempotent session caching."""

    def __init__(self, *, base_checkout_url: str = "https://checkout.pricepilot.test") -> None:
        self._base_url = base_checkout_url.rstrip("/")
        self._sessions_by_key: dict[str, CheckoutSession] = {}

    def create_checkout_session(
        self,
        *,
        user_id: str,
        plan_tier: str,
        amount: Decimal,
        currency: str = "USD",
        idempotency_key: str | None = None,
    ) -> CheckoutSession:
        """Create or replay a test-mode checkout session using idempotency_key."""
        key = idempotency_key or f"idem_{uuid.uuid4().hex[:16]}"
        if key in self._sessions_by_key:
            return self._sessions_by_key[key]

        session_id = f"cs_test_{uuid.uuid4().hex[:16]}"
        session = CheckoutSession(
            session_id=session_id,
            provider="stripe_test",
            checkout_url=f"{self._base_url}/pay/{session_id}?plan={plan_tier}&user={user_id}",
            amount=amount.quantize(Decimal("0.01")),
            currency=currency.upper(),
            status="open",
            is_test_mode=True,
            idempotency_key=key,
        )
        self._sessions_by_key[key] = session
        return session

    def refund_payment(
        self,
        *,
        payment_id: str,
        amount: Decimal,
        reason: str = "requested_by_customer",
    ) -> RefundResult:
        """Simulate a test-mode refund."""
        if amount <= 0:
            raise ValueError("Refund amount must be positive")
        _ = reason
        return RefundResult(
            refund_id=f"re_test_{uuid.uuid4().hex[:16]}",
            payment_id=payment_id,
            amount=amount.quantize(Decimal("0.01")),
            status="succeeded",
        )
