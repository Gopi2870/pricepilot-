"""Price-drop alert evaluator creating user notifications when targets are met."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalog import Variant
from app.models.retail import ProductMapping
from app.models.tracking import Notification, PriceAlert


async def evaluate_active_price_alerts(session: AsyncSession) -> tuple[int, int]:
    """Evaluate active alerts against current in-stock offers and emit notifications."""
    alerts = (
        await session.scalars(select(PriceAlert).where(PriceAlert.is_active.is_(True)))
    ).all()

    evaluated = 0
    triggered = 0
    now = datetime.now(UTC)

    for alert in alerts:
        evaluated += 1
        variant = await session.scalar(
            select(Variant)
            .where(Variant.id == alert.variant_id)
            .options(selectinload(Variant.product))
        )
        if variant is None:
            continue

        mappings = (
            await session.scalars(
                select(ProductMapping)
                .where(ProductMapping.variant_id == variant.id)
                .options(
                    selectinload(ProductMapping.current_price),
                    selectinload(ProductMapping.store),
                )
            )
        ).all()

        in_stock_offers = [
            (m.current_price.price + m.current_price.shipping_cost, m.store.name)
            for m in mappings
            if m.current_price is not None and m.current_price.in_stock
        ]
        if not in_stock_offers:
            continue

        best_total, best_store = min(in_stock_offers, key=lambda pair: pair[0])
        if best_total <= alert.target_price:
            # Avoid duplicate triggers within the same evaluation pass if already triggered recently
            if alert.last_triggered_at is not None:
                continue
            alert.last_triggered_at = now
            session.add(
                Notification(
                    user_id=alert.user_id,
                    channel="in_app",
                    notification_type="price_drop",
                    title=f"Price drop: {variant.product.title}",
                    body=(
                        f"Good news! {variant.product.title} is now ${best_total:.2f} at "
                        f"{best_store}, which meets your ${alert.target_price:.2f} target."
                    ),
                    action_url=f"/products/{variant.product.slug}",
                    sent_at=now,
                )
            )
            triggered += 1

    await session.flush()
    return evaluated, triggered
