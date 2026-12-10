"""SaaS subscription (MRR/ARR/ARPU/churn) and affiliate revenue (EPC/GMV) analytics."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.commerce import (
    AffiliateClick,
    AffiliateConversion,
    Payment,
    Subscription,
)
from app.services.monetization.plans import PLAN_CATALOG


@dataclass(frozen=True, slots=True)
class SaaSRevenueSummary:
    """Subscription revenue KPIs across active and churned accounts."""

    active_paid_subscriptions: int
    free_subscriptions: int
    canceled_subscriptions: int
    mrr: Decimal
    arr: Decimal
    arpu: Decimal
    churn_rate_pct: float
    total_payment_volume: Decimal


@dataclass(frozen=True, slots=True)
class AffiliateRevenueSummary:
    """Affiliate click, conversion, GMV, commission, and EPC metrics."""

    total_clicks: int
    confirmed_conversions: int
    conversion_rate_pct: float
    total_gmv: Decimal
    total_commission: Decimal
    epc: Decimal


@dataclass(frozen=True, slots=True)
class CombinedRevenueReport:
    """Unified SaaS + Affiliate monetization dashboard summary."""

    saas: SaaSRevenueSummary
    affiliate: AffiliateRevenueSummary
    total_monthly_run_rate: Decimal


class RevenueAnalyticsService:
    """Computes real-time SaaS and affiliate monetization KPIs from the database."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def compute_saas_metrics(self) -> SaaSRevenueSummary:
        """Compute MRR, ARR, ARPU, churn rate, and settled payment volume."""
        subs = (await self._session.scalars(select(Subscription))).all()
        pro_monthly = PLAN_CATALOG["pro"].monthly_price

        active_paid = sum(
            1
            for s in subs
            if s.plan_tier.lower() in {"pro", "premium"} and s.status == "active"
        )
        free_count = sum(1 for s in subs if s.plan_tier.lower() == "free")
        canceled_count = sum(1 for s in subs if s.status in {"canceled", "expired"})

        mrr = (Decimal(active_paid) * pro_monthly).quantize(Decimal("0.01"))
        arr = (mrr * Decimal("12")).quantize(Decimal("0.01"))
        arpu = (
            (mrr / Decimal(active_paid)).quantize(Decimal("0.01"))
            if active_paid > 0
            else Decimal("0.00")
        )

        total_paid_ever = active_paid + canceled_count
        churn = (
            round((canceled_count / total_paid_ever) * 100.0, 2)
            if total_paid_ever > 0
            else 0.0
        )

        paid_sum_stmt = select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.status == "succeeded"
        )
        total_volume = Decimal(
            str((await self._session.execute(paid_sum_stmt)).scalar_one())
        ).quantize(Decimal("0.01"))

        return SaaSRevenueSummary(
            active_paid_subscriptions=active_paid,
            free_subscriptions=free_count,
            canceled_subscriptions=canceled_count,
            mrr=mrr,
            arr=arr,
            arpu=arpu,
            churn_rate_pct=churn,
            total_payment_volume=total_volume,
        )

    async def compute_affiliate_metrics(self) -> AffiliateRevenueSummary:
        """Compute affiliate clicks, confirmed conversions, GMV, commissions, and EPC."""
        clicks = int(
            (await self._session.execute(select(func.count(AffiliateClick.id)))).scalar_one()
        )
        convs = (await self._session.scalars(select(AffiliateConversion))).all()
        confirmed = [c for c in convs if c.status != "out_of_window"]

        gmv = sum((c.order_value for c in confirmed), Decimal("0.00")).quantize(
            Decimal("0.01")
        )
        commissions = sum((c.commission_amount for c in confirmed), Decimal("0.00")).quantize(
            Decimal("0.01")
        )
        conv_rate = round((len(confirmed) / clicks) * 100.0, 2) if clicks > 0 else 0.0
        epc = (
            (commissions / Decimal(clicks)).quantize(Decimal("0.01"))
            if clicks > 0
            else Decimal("0.00")
        )

        return AffiliateRevenueSummary(
            total_clicks=clicks,
            confirmed_conversions=len(confirmed),
            conversion_rate_pct=conv_rate,
            total_gmv=gmv,
            total_commission=commissions,
            epc=epc,
        )

    async def build_combined_report(self) -> CombinedRevenueReport:
        """Aggregate SaaS and affiliate metrics into a unified revenue report."""
        saas = await self.compute_saas_metrics()
        affiliate = await self.compute_affiliate_metrics()
        return CombinedRevenueReport(
            saas=saas,
            affiliate=affiliate,
            total_monthly_run_rate=(saas.mrr + affiliate.total_commission).quantize(
                Decimal("0.01")
            ),
        )
