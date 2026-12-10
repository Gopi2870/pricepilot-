"""Pydantic schemas for Phase 19 production monetization and affiliate APIs."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class EntitlementsOut(BaseModel):
    """Active feature entitlements for the authenticated user."""

    plan_tier: str
    max_price_alerts: int
    max_wishlist_items: int
    max_forecast_horizon_days: int
    daily_assistant_queries: int
    bundle_optimizer_enabled: bool
    export_csv_enabled: bool


class BillingQuoteOut(BaseModel):
    """Calculated checkout quote with proration and trial eligibility."""

    plan_tier: str
    billing_cycle: str
    subtotal: Decimal
    proration_credit: Decimal
    amount_due: Decimal
    trial_days: int


class MonetizationCheckoutRequest(BaseModel):
    """Request to initiate a test-mode Stripe checkout session."""

    plan_tier: str = Field(default="pro", pattern="^(pro|premium)$")
    billing_cycle: str = Field(default="monthly", pattern="^(monthly|annual)$")
    idempotency_key: str | None = Field(default=None, max_length=120)


class StripeCheckoutOut(BaseModel):
    """Created payment provider checkout session."""

    session_id: str
    provider: str
    checkout_url: str
    amount: Decimal
    currency: str
    status: str
    is_test_mode: bool


class WebhookAckOut(BaseModel):
    """Acknowledgement returned to payment webhook callers."""

    received: bool
    processed: bool
    event_id: str
    event_type: str
    detail: str


class ManagedLinkOut(BaseModel):
    """Signed outbound affiliate link with tracking code."""

    tracking_code: str
    outbound_url: str
    network_key: str
    domain: str
    signature: str
    throttled: bool = False


class CombinedRevenueOut(BaseModel):
    """Admin SaaS + affiliate revenue analytics report."""

    active_paid_subscriptions: int
    free_subscriptions: int
    canceled_subscriptions: int
    mrr: Decimal
    arr: Decimal
    arpu: Decimal
    churn_rate_pct: float
    total_payment_volume: Decimal
    total_clicks: int
    confirmed_conversions: int
    conversion_rate_pct: float
    total_gmv: Decimal
    total_commission: Decimal
    epc: Decimal
    total_monthly_run_rate: Decimal
