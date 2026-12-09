"""Premium subscription billing and affiliate attribution endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_optional_user, require_roles
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.commerce import (
    AffiliateAnalyticsOut,
    AffiliateClickOut,
    AffiliateConversionCreate,
    CheckoutRequest,
    CheckoutResponse,
    PlanInfoOut,
    SubscriptionOut,
)
from app.services.commerce_service import PLANS, CommerceError, CommerceService

router = APIRouter(prefix="/commerce", tags=["commerce"])


@router.get("/plans", response_model=list[PlanInfoOut])
async def list_plans() -> list[PlanInfoOut]:
    """List available Free and Pro membership plans."""
    return PLANS


@router.get("/subscription", response_model=SubscriptionOut)
async def get_my_subscription(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SubscriptionOut:
    """Fetch the current user's active subscription."""
    sub = await CommerceService(session).get_or_create_subscription(current_user)
    return SubscriptionOut(
        id=sub.id,
        plan_tier=sub.plan_tier,
        status=sub.status,
        current_period_start=sub.current_period_start,
        current_period_end=sub.current_period_end,
    )


@router.post("/subscription/checkout", response_model=CheckoutResponse)
async def upgrade_subscription(
    payload: CheckoutRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CheckoutResponse:
    """Upgrade the authenticated user to PricePilot Pro."""
    return await CommerceService(session).upgrade_to_premium(
        user=current_user,
        billing_cycle=payload.billing_cycle,
    )


@router.post("/affiliates/click/{mapping_id}", response_model=AffiliateClickOut)
async def track_affiliate_click(
    mapping_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User | None, Depends(get_optional_user)],
    referer: Annotated[str | None, Header()] = None,
) -> AffiliateClickOut:
    """Record an outbound affiliate click and return the attributed store URL."""
    try:
        return await CommerceService(session).record_affiliate_click(
            mapping_id=mapping_id,
            user_id=current_user.id if current_user else None,
            referrer=referer,
        )
    except CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post(
    "/affiliates/conversions",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def record_affiliate_conversion(
    payload: AffiliateConversionCreate,
    _admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Record a confirmed affiliate conversion (admin/partner webhook)."""
    try:
        await CommerceService(session).record_affiliate_conversion(
            tracking_code=payload.tracking_code,
            order_value=payload.order_value,
            commission_amount=payload.commission_amount,
            currency=payload.currency,
        )
        return MessageResponse(message="Affiliate conversion recorded.")
    except CommerceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/affiliates/analytics", response_model=AffiliateAnalyticsOut)
async def get_affiliate_analytics(
    _admin: Annotated[User, Depends(require_roles("admin"))],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AffiliateAnalyticsOut:
    """Return aggregate affiliate clicks, conversions, and commissions."""
    return await CommerceService(session).get_affiliate_analytics()
