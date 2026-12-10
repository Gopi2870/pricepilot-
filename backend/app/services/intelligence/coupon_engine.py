"""Authorized coupon discovery, eligibility validation, and discount calculation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal


@dataclass(frozen=True)
class CouponOffer:
    """Authorized promotional coupon sourced from an affiliate or store feed."""

    code: str
    store_slug: str
    discount_type: Literal["percent", "fixed"]
    discount_value: Decimal
    min_order_amount: Decimal = Decimal("0.00")
    max_discount_amount: Decimal | None = None
    allowed_categories: tuple[str, ...] = ()
    expires_at: datetime | None = None
    stackable: bool = False
    source: str = "authorized_feed"


@dataclass(frozen=True)
class CouponEvaluation:
    """Validation and savings outcome for a single coupon."""

    code: str
    eligible: bool
    discount_amount: Decimal
    final_price: Decimal
    reason: str
    stackable: bool = False


class CouponDiscoveryEngine:
    """Validates coupon eligibility and finds the best non-stackable or stackable savings."""

    @staticmethod
    def _quantize(value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def evaluate_coupon(
        self,
        coupon: CouponOffer,
        *,
        cart_subtotal: Decimal,
        category: str | None = None,
        store_slug: str | None = None,
        now: datetime | None = None,
    ) -> CouponEvaluation:
        """Check whether a coupon applies to the given cart and compute its savings."""
        ref_now = now or datetime.now(UTC)
        subtotal = self._quantize(max(Decimal("0.00"), cart_subtotal))

        if store_slug and coupon.store_slug.lower() != store_slug.lower():
            return CouponEvaluation(
                code=coupon.code,
                eligible=False,
                discount_amount=Decimal("0.00"),
                final_price=subtotal,
                reason="Coupon belongs to a different store.",
                stackable=coupon.stackable,
            )

        if coupon.expires_at is not None:
            exp = (
                coupon.expires_at
                if coupon.expires_at.tzinfo
                else coupon.expires_at.replace(tzinfo=UTC)
            )
            if exp <= ref_now:
                return CouponEvaluation(
                    code=coupon.code,
                    eligible=False,
                    discount_amount=Decimal("0.00"),
                    final_price=subtotal,
                    reason="This coupon has expired.",
                    stackable=coupon.stackable,
                )

        if subtotal < coupon.min_order_amount:
            return CouponEvaluation(
                code=coupon.code,
                eligible=False,
                discount_amount=Decimal("0.00"),
                final_price=subtotal,
                reason=f"Requires a minimum order of ${coupon.min_order_amount:.2f}.",
                stackable=coupon.stackable,
            )

        if coupon.allowed_categories:
            allowed = {c.lower() for c in coupon.allowed_categories}
            if not category or category.lower() not in allowed:
                return CouponEvaluation(
                    code=coupon.code,
                    eligible=False,
                    discount_amount=Decimal("0.00"),
                    final_price=subtotal,
                    reason="Not valid for this product category.",
                    stackable=coupon.stackable,
                )

        if coupon.discount_type == "percent":
            raw_discount = subtotal * (coupon.discount_value / Decimal("100"))
        else:
            raw_discount = coupon.discount_value

        if coupon.max_discount_amount is not None:
            raw_discount = min(raw_discount, coupon.max_discount_amount)

        discount = self._quantize(min(raw_discount, subtotal))
        final_price = self._quantize(subtotal - discount)
        return CouponEvaluation(
            code=coupon.code,
            eligible=True,
            discount_amount=discount,
            final_price=final_price,
            reason=f"Saves ${discount:.2f} via {coupon.source}.",
            stackable=coupon.stackable,
        )

    def best_coupon_combo(
        self,
        coupons: list[CouponOffer],
        *,
        cart_subtotal: Decimal,
        category: str | None = None,
        store_slug: str | None = None,
        now: datetime | None = None,
    ) -> tuple[list[CouponEvaluation], Decimal, Decimal]:
        """Select the highest-savings valid single coupon or stackable combination."""
        subtotal = self._quantize(max(Decimal("0.00"), cart_subtotal))
        evaluations = [
            self.evaluate_coupon(
                coupon,
                cart_subtotal=subtotal,
                category=category,
                store_slug=store_slug,
                now=now,
            )
            for coupon in coupons
        ]
        eligible = [ev for ev in evaluations if ev.eligible]
        if not eligible:
            return [], Decimal("0.00"), subtotal

        best_single = max(eligible, key=lambda ev: ev.discount_amount)
        stackable_coupons = [c for c in coupons if c.stackable]
        if len(stackable_coupons) < 2:
            return [best_single], best_single.discount_amount, best_single.final_price

        # Apply stackable coupons sequentially in descending value
        remaining = subtotal
        applied_stack: list[CouponEvaluation] = []
        total_stack_discount = Decimal("0.00")
        for coupon in sorted(stackable_coupons, key=lambda c: c.discount_value, reverse=True):
            ev = self.evaluate_coupon(
                coupon,
                cart_subtotal=remaining,
                category=category,
                store_slug=store_slug,
                now=now,
            )
            if ev.eligible and ev.discount_amount > 0:
                applied_stack.append(ev)
                total_stack_discount = self._quantize(total_stack_discount + ev.discount_amount)
                remaining = ev.final_price

        if total_stack_discount > best_single.discount_amount:
            return applied_stack, total_stack_discount, remaining
        return [best_single], best_single.discount_amount, best_single.final_price
