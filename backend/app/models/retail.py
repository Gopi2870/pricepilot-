"""Retailer, seller, price comparison, price history, and coupon ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Store(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Retail store or marketplace integrated via authorized API/feed."""

    __tablename__ = "stores"

    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    provider_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    trust_score: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), default=Decimal("4.50"), nullable=False
    )

    sellers: Mapped[list[Seller]] = relationship(
        "Seller", back_populates="store", cascade="all, delete-orphan"
    )
    mappings: Mapped[list[ProductMapping]] = relationship(
        "ProductMapping", back_populates="store", cascade="all, delete-orphan"
    )
    coupons: Mapped[list[Coupon]] = relationship(
        "Coupon", back_populates="store", cascade="all, delete-orphan"
    )


class Seller(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Marketplace seller operating within a store."""

    __tablename__ = "sellers"
    __table_args__ = (UniqueConstraint("store_id", "external_seller_id", name="uq_store_seller"),)

    store_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stores.id", ondelete="CASCADE"), nullable=False
    )
    external_seller_id: Mapped[str] = mapped_column(String(120), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    rating: Mapped[Decimal | None] = mapped_column(Numeric(3, 2), nullable=True)
    is_official: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    store: Mapped[Store] = relationship("Store", back_populates="sellers")


class ProductMapping(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Maps a canonical product variant to a store's external listing."""

    __tablename__ = "product_mappings"
    __table_args__ = (
        UniqueConstraint("store_id", "external_product_id", name="uq_store_external_product"),
        Index("ix_product_mappings_variant_store", "variant_id", "store_id"),
    )

    variant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("variants.id", ondelete="CASCADE"), nullable=False
    )
    store_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stores.id", ondelete="CASCADE"), nullable=False
    )
    seller_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sellers.id", ondelete="SET NULL"), nullable=True
    )
    external_product_id: Mapped[str] = mapped_column(String(160), nullable=False)
    product_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    affiliate_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    match_confidence: Mapped[Decimal] = mapped_column(
        Numeric(4, 3), default=Decimal("1.000"), nullable=False
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    variant: Mapped[object] = relationship("Variant", back_populates="mappings")
    store: Mapped[Store] = relationship("Store", back_populates="mappings")
    current_price: Mapped[ProductPrice | None] = relationship(
        "ProductPrice", back_populates="mapping", uselist=False, cascade="all, delete-orphan"
    )
    price_history: Mapped[list[PriceHistory]] = relationship(
        "PriceHistory", back_populates="mapping", cascade="all, delete-orphan"
    )


class ProductPrice(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Latest observed price, shipping cost, and stock status for a store listing."""

    __tablename__ = "product_prices"
    __table_args__ = (
        CheckConstraint("price >= 0", name="non_negative_price"),
        CheckConstraint("shipping_cost >= 0", name="non_negative_shipping"),
    )

    mapping_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("product_mappings.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    original_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    shipping_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    stock_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    mapping: Mapped[ProductMapping] = relationship("ProductMapping", back_populates="current_price")


class PriceHistory(Base, UUIDPrimaryKeyMixin):
    """Time-series price observation for historical charts and ML forecasting."""

    __tablename__ = "price_history"
    __table_args__ = (Index("ix_price_history_mapping_observed", "mapping_id", "observed_at"),)

    mapping_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("product_mappings.id", ondelete="CASCADE"), nullable=False
    )
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    shipping_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_attribution: Mapped[str] = mapped_column(String(120), nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    mapping: Mapped[ProductMapping] = relationship("ProductMapping", back_populates="price_history")


class Coupon(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Authorized coupon or promotional code linked to a store."""

    __tablename__ = "coupons"

    store_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    discount_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    min_spend: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    store: Mapped[Store] = relationship("Store", back_populates="coupons")
