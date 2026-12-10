"""Tests for Phase 22 authorized coupon discovery and validation engine."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.services.intelligence.coupon_engine import CouponDiscoveryEngine, CouponOffer


def test_coupon_engine_validates_constraints_and_picks_best_combo() -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    engine = CouponDiscoveryEngine()

    coupons = [
        CouponOffer(
            code="EXPIRED10",
            store_slug="audio-direct",
            discount_type="percent",
            discount_value=Decimal("10"),
            expires_at=now - timedelta(days=1),
        ),
        CouponOffer(
            code="SAVE15",
            store_slug="audio-direct",
            discount_type="percent",
            discount_value=Decimal("15"),
            max_discount_amount=Decimal("30.00"),
            allowed_categories=("audio",),
            stackable=True,
        ),
        CouponOffer(
            code="EXTRA10",
            store_slug="audio-direct",
            discount_type="fixed",
            discount_value=Decimal("10.00"),
            min_order_amount=Decimal("100.00"),
            stackable=True,
        ),
        CouponOffer(
            code="BIG25",
            store_slug="audio-direct",
            discount_type="fixed",
            discount_value=Decimal("25.00"),
            stackable=False,
        ),
    ]

    expired = engine.evaluate_coupon(
        coupons[0],
        cart_subtotal=Decimal("200.00"),
        category="audio",
        store_slug="audio-direct",
        now=now,
    )
    assert expired.eligible is False
    assert "expired" in expired.reason.lower()

    applied, total_saved, final_price = engine.best_coupon_combo(
        coupons,
        cart_subtotal=Decimal("200.00"),
        category="audio",
        store_slug="audio-direct",
        now=now,
    )
    assert len(applied) == 2
    assert total_saved == Decimal("40.00")
    assert final_price == Decimal("160.00")
