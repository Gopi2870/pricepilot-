"""Affiliate click throttling, attribution window validation, and conversion reconciliation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.commerce import AffiliateClick, AffiliateConversion


class AttributionError(Exception):
    """Raised when an affiliate click or conversion cannot be attributed."""


@dataclass(frozen=True, slots=True)
class AttributionDecision:
    """Result of evaluating whether a conversion falls inside the attribution window."""

    eligible: bool
    tracking_code: str
    click_id: uuid.UUID | None
    days_since_click: float
    window_days: int
    reason: str


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def evaluate_conversion_window(
    clicked_at: datetime,
    converted_at: datetime,
    *,
    window_days: int = 30,
    tracking_code: str = "",
    click_id: uuid.UUID | None = None,
) -> AttributionDecision:
    """Check whether converted_at occurred within [clicked_at, clicked_at + window_days]."""
    c_at = _ensure_utc(clicked_at)
    v_at = _ensure_utc(converted_at)
    delta_days = (v_at - c_at).total_seconds() / 86400.0

    if delta_days < 0:
        return AttributionDecision(
            eligible=False,
            tracking_code=tracking_code,
            click_id=click_id,
            days_since_click=round(delta_days, 3),
            window_days=window_days,
            reason="Conversion timestamp predates the recorded affiliate click.",
        )

    if delta_days > window_days:
        return AttributionDecision(
            eligible=False,
            tracking_code=tracking_code,
            click_id=click_id,
            days_since_click=round(delta_days, 3),
            window_days=window_days,
            reason=(
                f"Conversion occurred {delta_days:.1f}d after click "
                f"(window: {window_days}d)."
            ),
        )

    return AttributionDecision(
        eligible=True,
        tracking_code=tracking_code,
        click_id=click_id,
        days_since_click=round(delta_days, 3),
        window_days=window_days,
        reason="Conversion falls within the active attribution window.",
    )


class AffiliateAttributionService:
    """DB-backed click throttling and conversion attribution reconciliation."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def record_click_with_throttle(
        self,
        mapping_id: uuid.UUID,
        *,
        user_id: uuid.UUID | None,
        tracking_code: str,
        referrer: str | None = None,
        throttle_seconds: int = 10,
    ) -> tuple[AffiliateClick, bool]:
        """Persist an affiliate click unless a recent duplicate exists within throttle_seconds."""
        if user_id is not None and throttle_seconds > 0:
            cutoff = datetime.now(UTC) - timedelta(seconds=throttle_seconds)
            stmt = (
                select(AffiliateClick)
                .where(
                    AffiliateClick.user_id == user_id,
                    AffiliateClick.mapping_id == mapping_id,
                    AffiliateClick.created_at >= cutoff,
                )
                .order_by(AffiliateClick.created_at.desc())
                .limit(1)
            )
            recent = (await self._session.execute(stmt)).scalar_one_or_none()
            if recent is not None:
                return recent, True

        click = AffiliateClick(
            user_id=user_id,
            mapping_id=mapping_id,
            tracking_code=tracking_code,
            referrer=referrer,
        )
        self._session.add(click)
        await self._session.flush()
        return click, False

    async def reconcile_conversion(
        self,
        tracking_code: str,
        *,
        order_value: Decimal,
        commission_amount: Decimal,
        currency: str = "USD",
        window_days: int = 30,
        converted_at: datetime | None = None,
    ) -> tuple[AffiliateConversion, AttributionDecision]:
        """Look up click by tracking_code, verify attribution window, and persist conversion."""
        stmt = select(AffiliateClick).where(AffiliateClick.tracking_code == tracking_code)
        click = (await self._session.execute(stmt)).scalar_one_or_none()
        if click is None:
            raise AttributionError(f"Unknown tracking code: {tracking_code}")

        conv_time = converted_at or datetime.now(UTC)
        decision = evaluate_conversion_window(
            click.created_at,
            conv_time,
            window_days=window_days,
            tracking_code=tracking_code,
            click_id=click.id,
        )
        conversion = AffiliateConversion(
            click_id=click.id,
            order_value=order_value.quantize(Decimal("0.01")),
            commission_amount=(
                commission_amount.quantize(Decimal("0.01"))
                if decision.eligible
                else Decimal("0.00")
            ),
            currency=currency.upper(),
            status="confirmed" if decision.eligible else "out_of_window",
            converted_at=conv_time,
        )
        self._session.add(conversion)
        await self._session.flush()
        return conversion, decision
