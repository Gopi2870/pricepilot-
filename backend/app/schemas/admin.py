"""Pydantic schemas for the PricePilot Administration Console."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class AdminOverviewOut(BaseModel):
    total_users: int
    active_users: int
    total_products: int
    total_stores: int
    active_alerts: int
    ai_model_versions: int
    subscription_revenue: Decimal
    affiliate_commission: Decimal


class AdminUserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    is_email_verified: bool
    created_at: datetime


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    role: str | None = None


class AdminStoreOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    domain: str
    provider_key: str
    is_active: bool
    trust_score: Decimal


class AdminStoreUpdate(BaseModel):
    is_active: bool


class AdminModelVersionOut(BaseModel):
    id: uuid.UUID
    model_name: str
    version: str
    algorithm: str
    metrics: dict[str, object]
    is_active: bool
    trained_at: datetime


class AuditLogOut(BaseModel):
    id: uuid.UUID
    actor_id: uuid.UUID | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    details: dict[str, object]
    created_at: datetime
