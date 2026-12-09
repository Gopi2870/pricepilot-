"""Repositories for price alerts, wishlists, and user notifications."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalog import Variant
from app.models.retail import ProductMapping
from app.models.tracking import Notification, PriceAlert, Wishlist, WishlistItem
from app.schemas.tracking import PriceAlertOut, WishlistItemOut, WishlistOut


async def _variant_best_price(session: AsyncSession, variant_id: uuid.UUID) -> Decimal | None:
    stmt = (
        select(ProductMapping)
        .where(ProductMapping.variant_id == variant_id)
        .options(selectinload(ProductMapping.current_price))
    )
    mappings = (await session.scalars(stmt)).all()
    totals = [
        m.current_price.price + m.current_price.shipping_cost
        for m in mappings
        if m.current_price is not None and m.current_price.in_stock
    ]
    return min(totals) if totals else None


class TrackingRepository:
    """Persistence operations for price alerts, wishlists, and notifications."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_variant(self, variant_id: uuid.UUID) -> Variant | None:
        stmt = (
            select(Variant)
            .where(Variant.id == variant_id)
            .options(selectinload(Variant.product))
        )
        return await self.session.scalar(stmt)

    async def list_alerts(self, user_id: uuid.UUID) -> list[PriceAlertOut]:
        stmt = (
            select(PriceAlert)
            .where(PriceAlert.user_id == user_id)
            .order_by(PriceAlert.created_at.desc())
        )
        alerts = (await self.session.scalars(stmt)).all()
        results: list[PriceAlertOut] = []
        for alert in alerts:
            variant = await self.get_variant(alert.variant_id)
            if variant is None:
                continue
            best_price = await _variant_best_price(self.session, variant.id)
            results.append(
                PriceAlertOut(
                    id=alert.id,
                    variant_id=alert.variant_id,
                    product_title=variant.product.title,
                    product_slug=variant.product.slug,
                    variant_title=variant.title,
                    target_price=alert.target_price,
                    current_best_price=best_price,
                    currency=alert.currency,
                    is_active=alert.is_active,
                    notify_email=alert.notify_email,
                    notify_push=alert.notify_push,
                    last_triggered_at=alert.last_triggered_at,
                    created_at=alert.created_at,
                )
            )
        return results

    async def create_alert(
        self,
        *,
        user_id: uuid.UUID,
        variant_id: uuid.UUID,
        target_price: Decimal,
        currency: str,
        notify_email: bool,
        notify_push: bool,
    ) -> PriceAlertOut | None:
        variant = await self.get_variant(variant_id)
        if variant is None:
            return None

        alert = PriceAlert(
            user_id=user_id,
            variant_id=variant_id,
            target_price=target_price,
            currency=currency.upper(),
            notify_email=notify_email,
            notify_push=notify_push,
        )
        self.session.add(alert)
        await self.session.flush()
        best_price = await _variant_best_price(self.session, variant_id)
        return PriceAlertOut(
            id=alert.id,
            variant_id=alert.variant_id,
            product_title=variant.product.title,
            product_slug=variant.product.slug,
            variant_title=variant.title,
            target_price=alert.target_price,
            current_best_price=best_price,
            currency=alert.currency,
            is_active=alert.is_active,
            notify_email=alert.notify_email,
            notify_push=alert.notify_push,
            last_triggered_at=alert.last_triggered_at,
            created_at=alert.created_at,
        )

    async def get_user_alert(
        self, alert_id: uuid.UUID, user_id: uuid.UUID
    ) -> PriceAlert | None:
        stmt = select(PriceAlert).where(
            PriceAlert.id == alert_id,
            PriceAlert.user_id == user_id,
        )
        return await self.session.scalar(stmt)

    async def delete_alert(self, alert: PriceAlert) -> None:
        await self.session.delete(alert)
        await self.session.flush()

    async def get_or_create_default_wishlist(self, user_id: uuid.UUID) -> Wishlist:
        stmt = (
            select(Wishlist)
            .where(Wishlist.user_id == user_id, Wishlist.is_default.is_(True))
            .options(selectinload(Wishlist.items))
        )
        wishlist = await self.session.scalar(stmt)
        if wishlist is None:
            wishlist = Wishlist(user_id=user_id, name="Saved Items", is_default=True)
            self.session.add(wishlist)
            await self.session.flush()
            wishlist = await self.session.scalar(stmt)
            assert wishlist is not None
        return wishlist

    async def get_wishlist_out(self, user_id: uuid.UUID) -> WishlistOut:
        wishlist = await self.get_or_create_default_wishlist(user_id)
        items_out: list[WishlistItemOut] = []
        for item in wishlist.items:
            variant = await self.get_variant(item.variant_id)
            if variant is None:
                continue
            best_price = await _variant_best_price(self.session, variant.id)
            items_out.append(
                WishlistItemOut(
                    id=item.id,
                    variant_id=item.variant_id,
                    product_title=variant.product.title,
                    product_slug=variant.product.slug,
                    variant_title=variant.title,
                    current_best_price=best_price,
                    notes=item.notes,
                    created_at=item.created_at,
                )
            )
        return WishlistOut(
            id=wishlist.id,
            name=wishlist.name,
            is_default=wishlist.is_default,
            items=items_out,
        )

    async def add_wishlist_item(
        self, *, user_id: uuid.UUID, variant_id: uuid.UUID, notes: str | None = None
    ) -> WishlistItemOut | None:
        variant = await self.get_variant(variant_id)
        if variant is None:
            return None
        wishlist = await self.get_or_create_default_wishlist(user_id)
        existing = await self.session.scalar(
            select(WishlistItem).where(
                WishlistItem.wishlist_id == wishlist.id,
                WishlistItem.variant_id == variant_id,
            )
        )
        if existing is None:
            existing = WishlistItem(
                wishlist_id=wishlist.id,
                variant_id=variant_id,
                notes=notes,
            )
            self.session.add(existing)
            await self.session.flush()
        elif notes is not None:
            existing.notes = notes
            await self.session.flush()

        best_price = await _variant_best_price(self.session, variant_id)
        return WishlistItemOut(
            id=existing.id,
            variant_id=existing.variant_id,
            product_title=variant.product.title,
            product_slug=variant.product.slug,
            variant_title=variant.title,
            current_best_price=best_price,
            notes=existing.notes,
            created_at=existing.created_at,
        )

    async def remove_wishlist_item(
        self, *, user_id: uuid.UUID, item_id: uuid.UUID
    ) -> bool:
        wishlist = await self.get_or_create_default_wishlist(user_id)
        item = await self.session.scalar(
            select(WishlistItem).where(
                WishlistItem.id == item_id,
                WishlistItem.wishlist_id == wishlist.id,
            )
        )
        if item is None:
            return False
        await self.session.delete(item)
        await self.session.flush()
        return True

    async def list_notifications(self, user_id: uuid.UUID) -> list[Notification]:
        stmt = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(50)
        )
        return list((await self.session.scalars(stmt)).all())

    async def mark_notification_read(
        self, *, user_id: uuid.UUID, notification_id: uuid.UUID
    ) -> Notification | None:
        stmt = select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
        notif = await self.session.scalar(stmt)
        if notif is None:
            return None
        notif.is_read = True
        await self.session.flush()
        return notif

    async def mark_all_notifications_read(self, user_id: uuid.UUID) -> int:
        stmt = (
            update(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
            .values(is_read=True)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        return int(getattr(result, "rowcount", 0) or 0)
