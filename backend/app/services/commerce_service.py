"""Business logic for subscriptions, payments, and affiliate click/conversion attribution."""

from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from urllib.parse import urlencode

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog
from app.models.commerce import AffiliateClick, AffiliateConversion, Payment, Subscription
from app.models.retail import ProductMapping
from app.models.user import User
from app.repositories.user_repository import RoleRepository
from app.schemas.commerce import (
    AffiliateAnalyticsOut,
    AffiliateClickOut,
    CheckoutResponse,
    PlanInfoOut,
    SubscriptionOut,
)

PLANS: list[PlanInfoOut] = [
    PlanInfoOut(
        tier="free",
        name="PricePilot Free",
        monthly_price=Decimal("0.00"),
        alert_limit=5,
        features=[
            "Multi-store price comparison",
            "90-day historical price charts",
            "Up to 5 active target-price alerts",
        ],
    ),
    PlanInfoOut(
        tier="premium",
        name="PricePilot Pro",
        monthly_price=Decimal("9.00"),
        alert_limit=None,
        features=[
            "Unlimited target-price alerts",
            "60-day AI price forecasting & seasonal analysis",
            "Weekly savings digest & instant drop priority",
            "Exportable comparison reports",
        ],
    ),
]


class CommerceError(Exception):
    """Domain error for billing or affiliate operations."""

    def __init__(self, message: str, status_code: int = status.HTTP_400_BAD_REQUEST) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class CommerceService:
    """Handles plan upgrades, payment recording, and affiliate attribution."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_or_create_subscription(self, user: User) -> Subscription:
        stmt = (
            select(Subscription)
            .where(Subscription.user_id == user.id)
            .order_by(Subscription.created_at.desc())
            .limit(1)
        )
        sub = await self.session.scalar(stmt)
        if sub is None:
            sub = Subscription(
                user_id=user.id,
                plan_tier="free",
                status="active",
                current_period_start=datetime.now(UTC),
            )
            self.session.add(sub)
            await self.session.flush()
        return sub

    async def upgrade_to_premium(
        self,
        *,
        user: User,
        billing_cycle: str = "monthly",
    ) -> CheckoutResponse:
        now = datetime.now(UTC)
        amount = Decimal("90.00") if billing_cycle == "yearly" else Decimal("9.00")
        duration = timedelta(days=365 if billing_cycle == "yearly" else 30)

        sub = await self.get_or_create_subscription(user)
        sub.plan_tier = "premium"
        sub.status = "active"
        sub.current_period_start = now
        sub.current_period_end = now + duration
        sub.provider_subscription_id = f"sub_dev_{secrets.token_hex(6)}"

        payment = Payment(
            subscription_id=sub.id,
            amount=amount,
            currency="USD",
            status="succeeded",
            provider_payment_id=f"pay_dev_{secrets.token_hex(6)}",
            paid_at=now,
        )
        self.session.add(payment)

        roles = await RoleRepository(self.session).ensure_default_roles()
        if user.role and user.role.name != "admin":
            user.role_id = roles["premium"].id
            user.role = roles["premium"]

        self.session.add(
            AuditLog(
                actor_id=user.id,
                action="subscription.upgrade",
                entity_type="subscription",
                entity_id=str(sub.id),
                details={
                    "plan_tier": "premium",
                    "billing_cycle": billing_cycle,
                    "amount": str(amount),
                },
            )
        )
        await self.session.flush()

        return CheckoutResponse(
            subscription=SubscriptionOut(
                id=sub.id,
                plan_tier=sub.plan_tier,
                status=sub.status,
                current_period_start=sub.current_period_start,
                current_period_end=sub.current_period_end,
            ),
            amount_charged=amount,
            currency="USD",
            message="Welcome to PricePilot Pro! Your upgraded limits are active now.",
        )

    async def record_affiliate_click(
        self,
        *,
        mapping_id: uuid.UUID,
        user_id: uuid.UUID | None,
        referrer: str | None = None,
    ) -> AffiliateClickOut:
        mapping = await self.session.scalar(
            select(ProductMapping).where(ProductMapping.id == mapping_id)
        )
        if mapping is None:
            raise CommerceError("Store offer not found.", status_code=status.HTTP_404_NOT_FOUND)

        tracking_code = f"pp_{secrets.token_urlsafe(8)}"
        click = AffiliateClick(
            user_id=user_id,
            mapping_id=mapping.id,
            tracking_code=tracking_code,
            referrer=referrer,
        )
        self.session.add(click)
        await self.session.flush()

        base_url = mapping.affiliate_url or mapping.product_url
        sep = "&" if "?" in base_url else "?"
        outbound = f"{base_url}{sep}{urlencode({'pp_ref': tracking_code})}"
        return AffiliateClickOut(tracking_code=tracking_code, outbound_url=outbound)

    async def record_affiliate_conversion(
        self,
        *,
        tracking_code: str,
        order_value: Decimal,
        commission_amount: Decimal,
        currency: str,
    ) -> AffiliateConversion:
        click = await self.session.scalar(
            select(AffiliateClick).where(AffiliateClick.tracking_code == tracking_code)
        )
        if click is None:
            raise CommerceError(
                "Affiliate tracking code not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        conversion = AffiliateConversion(
            click_id=click.id,
            order_value=order_value,
            commission_amount=commission_amount,
            currency=currency.upper(),
            status="confirmed",
            converted_at=datetime.now(UTC),
        )
        self.session.add(conversion)
        await self.session.flush()
        return conversion

    async def get_affiliate_analytics(self) -> AffiliateAnalyticsOut:
        total_clicks = int(
            await self.session.scalar(select(func.count()).select_from(AffiliateClick)) or 0
        )
        total_conversions = int(
            await self.session.scalar(select(func.count()).select_from(AffiliateConversion)) or 0
        )
        total_order_value = (
            await self.session.scalar(select(func.sum(AffiliateConversion.order_value)))
            or Decimal("0.00")
        )
        total_commission = (
            await self.session.scalar(select(func.sum(AffiliateConversion.commission_amount)))
            or Decimal("0.00")
        )
        conv_rate = (
            round((total_conversions / total_clicks) * 100.0, 2) if total_clicks > 0 else 0.0
        )
        return AffiliateAnalyticsOut(
            total_clicks=total_clicks,
            total_conversions=total_conversions,
            conversion_rate_percent=conv_rate,
            total_order_value=Decimal(total_order_value).quantize(Decimal("0.01")),
            total_commission=Decimal(total_commission).quantize(Decimal("0.01")),
        )
