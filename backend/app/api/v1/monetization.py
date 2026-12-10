"""Production monetization, webhook verification, affiliate link, and revenue APIs."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_optional_user, require_roles
from app.db.session import get_db_session
from app.models.commerce import Subscription
from app.models.retail import ProductMapping
from app.models.user import User
from app.schemas.monetization import (
    BillingQuoteOut,
    CombinedRevenueOut,
    EntitlementsOut,
    ManagedLinkOut,
    MonetizationCheckoutRequest,
    StripeCheckoutOut,
    WebhookAckOut,
)
from app.services.monetization.attribution import AffiliateAttributionService
from app.services.monetization.entitlements import get_entitlements
from app.services.monetization.link_manager import (
    UnsafeRedirectError,
    create_managed_affiliate_link,
)
from app.services.monetization.payment_provider import StripeTestPaymentProvider
from app.services.monetization.plans import calculate_billing_quote
from app.services.monetization.revenue_analytics import RevenueAnalyticsService
from app.services.monetization.webhooks import (
    WebhookEventProcessor,
    WebhookVerificationError,
    verify_webhook_signature,
)

router = APIRouter(prefix="/monetization", tags=["monetization"])
_payment_provider = StripeTestPaymentProvider()
_webhook_processor = WebhookEventProcessor()
_WEBHOOK_TEST_SECRET = "whsec_pricepilot_dev_secret"


async def _latest_subscription(session: AsyncSession, user_id: uuid.UUID) -> Subscription | None:
    stmt = (
        select(Subscription)
        .where(Subscription.user_id == user_id)
        .order_by(Subscription.created_at.desc())
        .limit(1)
    )
    return (await session.execute(stmt)).scalar_one_or_none()


@router.get("/entitlements", response_model=EntitlementsOut)
async def get_my_entitlements(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> EntitlementsOut:
    """Return active feature entitlements and quotas for the authenticated user."""
    sub = await _latest_subscription(session, current_user.id)
    tier = sub.plan_tier if sub else "free"
    sub_status = sub.status if sub else "active"
    ent = get_entitlements(tier, status=sub_status)
    return EntitlementsOut(
        plan_tier=ent.plan_tier,
        max_price_alerts=ent.max_price_alerts,
        max_wishlist_items=ent.max_wishlist_items,
        max_forecast_horizon_days=ent.max_forecast_horizon_days,
        daily_assistant_queries=ent.daily_assistant_queries,
        bundle_optimizer_enabled=ent.bundle_optimizer_enabled,
        export_csv_enabled=ent.export_csv_enabled,
    )


@router.get("/quote", response_model=BillingQuoteOut)
async def get_billing_quote(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    tier: Annotated[str, Query(pattern="^(free|pro|premium)$")] = "pro",
    billing_cycle: Annotated[str, Query(pattern="^(monthly|annual)$")] = "monthly",
) -> BillingQuoteOut:
    """Calculate a subscription checkout quote with trial and proration logic."""
    sub = await _latest_subscription(session, current_user.id)
    current_tier = sub.plan_tier if sub else "free"
    is_trial_eligible = sub is None
    quote = calculate_billing_quote(
        tier,
        billing_cycle,
        current_tier=current_tier,
        is_trial_eligible=is_trial_eligible,
    )
    return BillingQuoteOut(
        plan_tier=quote.plan_tier,
        billing_cycle=quote.billing_cycle,
        subtotal=quote.subtotal,
        proration_credit=quote.proration_credit,
        amount_due=quote.amount_due,
        trial_days=quote.trial_days,
    )


@router.post("/checkout", response_model=StripeCheckoutOut)
async def create_checkout_session(
    payload: MonetizationCheckoutRequest,
    current_user: Annotated[User, Depends(get_current_user)],
) -> StripeCheckoutOut:
    """Initialize an idempotent test-mode Stripe checkout session."""
    quote = calculate_billing_quote(payload.plan_tier, payload.billing_cycle)
    session_obj = _payment_provider.create_checkout_session(
        user_id=str(current_user.id),
        plan_tier=quote.plan_tier,
        amount=quote.amount_due,
        idempotency_key=payload.idempotency_key,
    )
    return StripeCheckoutOut(
        session_id=session_obj.session_id,
        provider=session_obj.provider,
        checkout_url=session_obj.checkout_url,
        amount=session_obj.amount,
        currency=session_obj.currency,
        status=session_obj.status,
        is_test_mode=session_obj.is_test_mode,
    )


@router.post("/webhooks/stripe", response_model=WebhookAckOut)
async def handle_stripe_webhook(
    request: Request,
    stripe_signature: Annotated[str | None, Header(alias="Stripe-Signature")] = None,
) -> WebhookAckOut:
    """Verify Stripe-compatible HMAC signature and dispatch idempotently."""
    raw_body = await request.body()
    try:
        event = verify_webhook_signature(
            raw_body,
            stripe_signature or "",
            _WEBHOOK_TEST_SECRET,
        )
    except WebhookVerificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    processed, detail = _webhook_processor.process(event)
    return WebhookAckOut(
        received=True,
        processed=processed,
        event_id=event.event_id,
        event_type=event.event_type,
        detail=detail,
    )


@router.post("/affiliates/link/{mapping_id}", response_model=ManagedLinkOut)
async def create_tracked_affiliate_link(
    mapping_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User | None, Depends(get_optional_user)],
    referer: Annotated[str | None, Header()] = None,
) -> ManagedLinkOut:
    """Validate merchant URL, apply network tag, sign link, and record throttled click."""
    stmt = (
        select(ProductMapping)
        .where(ProductMapping.id == mapping_id)
        .options(selectinload(ProductMapping.store))
    )
    mapping = (await session.execute(stmt)).scalar_one_or_none()
    if mapping is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product offer not found."
        )

    network_key = mapping.store.provider_key if mapping.store else "simulated"
    try:
        managed = create_managed_affiliate_link(
            mapping.product_url,
            network_key=network_key or "simulated",
        )
    except UnsafeRedirectError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    _click, throttled = await AffiliateAttributionService(session).record_click_with_throttle(
        mapping.id,
        user_id=current_user.id if current_user else None,
        tracking_code=managed.tracking_code,
        referrer=referer,
    )
    return ManagedLinkOut(
        tracking_code=managed.tracking_code,
        outbound_url=managed.outbound_url,
        network_key=managed.network_key,
        domain=managed.domain,
        signature=managed.signature,
        throttled=throttled,
    )


@router.get("/analytics/revenue", response_model=CombinedRevenueOut)
async def get_combined_revenue_analytics(
    _admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CombinedRevenueOut:
    """Return unified SaaS and affiliate revenue KPIs for administrators."""
    report = await RevenueAnalyticsService(session).build_combined_report()
    return CombinedRevenueOut(
        active_paid_subscriptions=report.saas.active_paid_subscriptions,
        free_subscriptions=report.saas.free_subscriptions,
        canceled_subscriptions=report.saas.canceled_subscriptions,
        mrr=report.saas.mrr,
        arr=report.saas.arr,
        arpu=report.saas.arpu,
        churn_rate_pct=report.saas.churn_rate_pct,
        total_payment_volume=report.saas.total_payment_volume,
        total_clicks=report.affiliate.total_clicks,
        confirmed_conversions=report.affiliate.confirmed_conversions,
        conversion_rate_pct=report.affiliate.conversion_rate_pct,
        total_gmv=report.affiliate.total_gmv,
        total_commission=report.affiliate.total_commission,
        epc=report.affiliate.epc,
        total_monthly_run_rate=report.total_monthly_run_rate,
    )
