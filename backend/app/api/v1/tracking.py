"""Price alerts, wishlists, and notification endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.repositories.tracking_repository import TrackingRepository
from app.schemas.auth import MessageResponse
from app.schemas.tracking import (
    AlertEvaluationSummary,
    NotificationOut,
    PriceAlertCreate,
    PriceAlertOut,
    PriceAlertUpdate,
    WishlistItemCreate,
    WishlistItemOut,
    WishlistOut,
)
from app.workers.alert_evaluator import evaluate_active_price_alerts

router = APIRouter(prefix="/tracking", tags=["tracking"])


@router.get("/alerts", response_model=list[PriceAlertOut])
async def list_alerts(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PriceAlertOut]:
    """List all price alerts configured by the current user."""
    return await TrackingRepository(session).list_alerts(current_user.id)


@router.post("/alerts", response_model=PriceAlertOut, status_code=status.HTTP_201_CREATED)
async def create_alert(
    payload: PriceAlertCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PriceAlertOut:
    """Create a new target-price alert for a product variant."""
    created = await TrackingRepository(session).create_alert(
        user_id=current_user.id,
        variant_id=payload.variant_id,
        target_price=payload.target_price,
        currency=payload.currency,
        notify_email=payload.notify_email,
        notify_push=payload.notify_push,
    )
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="We couldn't find that product variant.",
        )
    return created


@router.patch("/alerts/{alert_id}", response_model=MessageResponse)
async def update_alert(
    alert_id: uuid.UUID,
    payload: PriceAlertUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Update target price or notification channels for an existing alert."""
    repo = TrackingRepository(session)
    alert = await repo.get_user_alert(alert_id, current_user.id)
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Price alert not found.",
        )
    if payload.target_price is not None:
        alert.target_price = payload.target_price
        alert.last_triggered_at = None
    if payload.is_active is not None:
        alert.is_active = payload.is_active
    if payload.notify_email is not None:
        alert.notify_email = payload.notify_email
    if payload.notify_push is not None:
        alert.notify_push = payload.notify_push
    await session.flush()
    return MessageResponse(message="All done! We've updated your price alert.")


@router.delete("/alerts/{alert_id}", response_model=MessageResponse)
async def delete_alert(
    alert_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Delete a price alert."""
    repo = TrackingRepository(session)
    alert = await repo.get_user_alert(alert_id, current_user.id)
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Price alert not found.",
        )
    await repo.delete_alert(alert)
    return MessageResponse(message="Price alert removed.")


@router.post("/alerts/evaluate", response_model=AlertEvaluationSummary)
async def run_alert_evaluation(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AlertEvaluationSummary:
    """Trigger an on-demand evaluation of active price alerts."""
    _ = current_user
    evaluated, triggered = await evaluate_active_price_alerts(session)
    return AlertEvaluationSummary(evaluated=evaluated, triggered=triggered)


@router.get("/wishlists", response_model=WishlistOut)
async def get_wishlist(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WishlistOut:
    """Fetch the user's default wishlist and current best prices."""
    return await TrackingRepository(session).get_wishlist_out(current_user.id)


@router.post(
    "/wishlists/items",
    response_model=WishlistItemOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_wishlist_item(
    payload: WishlistItemCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> WishlistItemOut:
    """Save a product variant to the user's wishlist."""
    item = await TrackingRepository(session).add_wishlist_item(
        user_id=current_user.id,
        variant_id=payload.variant_id,
        notes=payload.notes,
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="We couldn't find that product variant.",
        )
    return item


@router.delete("/wishlists/items/{item_id}", response_model=MessageResponse)
async def remove_wishlist_item(
    item_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Remove an item from the user's wishlist."""
    removed = await TrackingRepository(session).remove_wishlist_item(
        user_id=current_user.id,
        item_id=item_id,
    )
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wishlist item not found.",
        )
    return MessageResponse(message="Removed from your wishlist.")


@router.get("/notifications", response_model=list[NotificationOut])
async def list_notifications(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[NotificationOut]:
    """List recent price-drop and wishlist notifications."""
    rows = await TrackingRepository(session).list_notifications(current_user.id)
    return [NotificationOut.model_validate(row) for row in rows]


@router.post("/notifications/{notification_id}/read", response_model=NotificationOut)
async def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> NotificationOut:
    """Mark a single notification as read."""
    row = await TrackingRepository(session).mark_notification_read(
        user_id=current_user.id,
        notification_id=notification_id,
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )
    return NotificationOut.model_validate(row)


@router.post("/notifications/read-all", response_model=MessageResponse)
async def mark_all_notifications_read(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Mark all unread notifications as read."""
    count = await TrackingRepository(session).mark_all_notifications_read(current_user.id)
    return MessageResponse(message=f"Marked {count} notifications as read.")
