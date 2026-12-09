"""Pydantic schemas for premium subscriptions, payments, and affiliate attribution."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class PlanInfoOut(BaseModel):
    tier: str
    name: str
    monthly_price: Decimal
    alert_limit: int | None = None
    features: list[str]


class SubscriptionOut(BaseModel):
    id: uuid.UUID
    plan_tier: str
    status: str
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None


class CheckoutRequest(BaseModel):
    plan_tier: str = Field(default="premium", pattern="^premium$")
    billing_cycle: str = Field(default="monthly", pattern="^(monthly|yearly)$")


class CheckoutResponse(BaseModel):
    subscription: SubscriptionOut
    amount_charged: Decimal
    currency: str
    message: str


class AffiliateClickOut(BaseModel):
    tracking_code: str
    outbound_url: str


class AffiliateConversionCreate(BaseModel):
    tracking_code: str = Field(min_length=4, max_length=64)
    order_value: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    commission_amount: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    currency: str = Field(default="USD", min_length=3, max_length=3)


class AffiliateAnalyticsOut(BaseModel):
    total_clicks: int
    total_conversions: int
    conversion_rate_percent: float
    total_order_value: Decimal
    total_commission: Decimal
