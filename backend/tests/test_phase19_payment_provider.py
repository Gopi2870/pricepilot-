"""Tests for Phase 19 PR #63: payment provider abstraction and test adapter."""

from decimal import Decimal

from app.services.monetization.payment_provider import StripeTestPaymentProvider


def test_stripe_test_provider_enforces_idempotency_and_refunds() -> None:
    provider = StripeTestPaymentProvider()

    s1 = provider.create_checkout_session(
        user_id="user-1",
        plan_tier="pro",
        amount=Decimal("9.99"),
        idempotency_key="checkout-key-1",
    )
    s2 = provider.create_checkout_session(
        user_id="user-1",
        plan_tier="pro",
        amount=Decimal("9.99"),
        idempotency_key="checkout-key-1",
    )
    assert s1.session_id == s2.session_id
    assert s1.is_test_mode is True
    assert s1.provider == "stripe_test"

    refund = provider.refund_payment(payment_id="pi_test_123", amount=Decimal("9.99"))
    assert refund.status == "succeeded"
    assert refund.amount == Decimal("9.99")
