"""Pydantic schemas for price alerts, wishlists, and notifications."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PriceAlertCreate(BaseModel):
    variant_id: uuid.UUID
    target_price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    notify_email: bool = True
    notify_push: bool = False


class PriceAlertUpdate(BaseModel):
    target_price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    is_active: bool | None = None
    notify_email: bool | None = None
    notify_push: bool | None = None


class PriceAlertOut(BaseModel):
    id: uuid.UUID
    variant_id: uuid.UUID
    product_title: str
    product_slug: str
    variant_title: str
    target_price: Decimal
    current_best_price: Decimal | None = None
    currency: str
    is_active: bool
    notify_email: bool
    notify_push: bool
    last_triggered_at: datetime | None = None
    created_at: datetime


class WishlistItemCreate(BaseModel):
    variant_id: uuid.UUID
    notes: str | None = Field(default=None, max_length=500)


class WishlistItemOut(BaseModel):
    id: uuid.UUID
    variant_id: uuid.UUID
    product_title: str
    product_slug: str
    variant_title: str
    current_best_price: Decimal | None = None
    notes: str | None = None
    created_at: datetime


class WishlistOut(BaseModel):
    id: uuid.UUID
    name: str
    is_default: bool
    items: list[WishlistItemOut]


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    channel: str
    notification_type: str
    title: str
    body: str
    action_url: str | None = None
    is_read: bool
    sent_at: datetime | None = None
    created_at: datetime


class AlertEvaluationSummary(BaseModel):
    evaluated: int
    triggered: int
