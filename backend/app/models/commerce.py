"""Subscriptions, payments, and affiliate attribution ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class Subscription(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """User membership plan (Free or Premium)."""

    __tablename__ = "subscriptions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    plan_tier: Mapped[str] = mapped_column(String(32), default="free", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    provider_subscription_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    current_period_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped[User] = relationship("User", back_populates="subscriptions")
    payments: Mapped[list[Payment]] = relationship(
        "Payment", back_populates="subscription", cascade="all, delete-orphan"
    )


class Payment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Payment transaction linked to a subscription."""

    __tablename__ = "payments"

    subscription_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    provider_payment_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    subscription: Mapped[Subscription] = relationship("Subscription", back_populates="payments")


class AffiliateClick(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Outbound affiliate click event for attribution and analytics."""

    __tablename__ = "affiliate_clicks"
    __table_args__ = (Index("ix_affiliate_clicks_mapping_created", "mapping_id", "created_at"),)

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    mapping_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("product_mappings.id", ondelete="CASCADE"), nullable=False
    )
    tracking_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    referrer: Mapped[str | None] = mapped_column(String(512), nullable=True)

    user: Mapped[User | None] = relationship("User", back_populates="affiliate_clicks")
    conversions: Mapped[list[AffiliateConversion]] = relationship(
        "AffiliateConversion", back_populates="click", cascade="all, delete-orphan"
    )


class AffiliateConversion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Confirmed affiliate conversion reported by a partner network."""

    __tablename__ = "affiliate_conversions"

    click_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("affiliate_clicks.id", ondelete="CASCADE"), nullable=False
    )
    order_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    commission_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    converted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    click: Mapped[AffiliateClick] = relationship("AffiliateClick", back_populates="conversions")
