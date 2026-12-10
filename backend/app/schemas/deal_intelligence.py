"""Pydantic schemas for Phase 22 deal intelligence endpoints."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class CouponOfferIn(BaseModel):
    """Authorized coupon candidate submitted for evaluation."""

    code: str = Field(min_length=1, max_length=64)
    store_slug: str = Field(min_length=1, max_length=64)
    discount_type: Literal["percent", "fixed"]
    discount_value: Decimal = Field(gt=0)
    min_order_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    max_discount_amount: Decimal | None = Field(default=None, gt=0)
    allowed_categories: list[str] = Field(default_factory=list)
    expires_at: datetime | None = None
    stackable: bool = False
    source: str = "authorized_feed"


class CouponEvaluateRequest(BaseModel):
    """Request to evaluate and pick the best coupon combo for a cart."""

    cart_subtotal: Decimal = Field(gt=0)
    store_slug: str = Field(min_length=1, max_length=64)
    category: str | None = None
    coupons: list[CouponOfferIn] = Field(min_length=1)


class CouponEvaluationOut(BaseModel):
    """Single evaluated coupon outcome."""

    code: str
    eligible: bool
    discount_amount: Decimal
    final_price: Decimal
    reason: str


class CouponEvaluateResponse(BaseModel):
    """Best single or stackable coupon combination outcome."""

    total_savings: Decimal
    final_price: Decimal
    applied_coupons: list[CouponEvaluationOut]


class LandedCostRequest(BaseModel):
    """Request to estimate shipping, regional tax, and total checkout cost."""

    item_price: Decimal = Field(ge=0)
    region_code: str = Field(default="US-TX", min_length=2, max_length=16)
    flat_shipping_rate: Decimal = Field(default=Decimal("7.99"), ge=0)
    free_shipping_threshold: Decimal | None = Field(default=Decimal("50.00"), ge=0)
    expedited: bool = False
    tax_included: bool = False


class LandedCostResponse(BaseModel):
    """Full checkout landed-cost breakdown."""

    item_price: Decimal
    shipping_cost: Decimal
    tax_amount: Decimal
    total_landed_cost: Decimal
    free_shipping_applied: bool
    tax_rate: Decimal
    region_code: str


class SellerScoreRequest(BaseModel):
    """Seller quality and fulfillment signals for trust scoring."""

    seller_name: str = Field(min_length=1, max_length=120)
    rating: float = Field(ge=0.0, le=5.0)
    review_count: int = Field(ge=0)
    on_time_fulfillment_rate: float = Field(default=0.95, ge=0.0, le=1.0)
    return_window_days: int = Field(default=30, ge=0)
    is_authorized_reseller: bool = False
    dispute_rate: float = Field(default=0.01, ge=0.0, le=1.0)


class SellerScoreResponse(BaseModel):
    """Seller trust score, tier, and shopper-facing summary."""

    seller_name: str
    trust_score: float
    tier: str
    flags: list[str]
    summary: str


class DealCandidateIn(BaseModel):
    """Deal candidate submitted for composite ranking."""

    deal_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=200)
    current_price: Decimal = Field(gt=0)
    typical_price: Decimal = Field(gt=0)
    seller_trust_score: float = Field(default=0.85, ge=0.0, le=1.0)
    suspicious_spike: bool = False
    expires_at: datetime | None = None
    popularity_score: float = Field(default=0.5, ge=0.0, le=1.0)


class RankedDealOut(BaseModel):
    """Ranked deal output."""

    deal_id: str
    title: str
    composite_score: float
    discount_pct: float
    is_verified_deal: bool
    badge: str
    reason: str
