"""Product catalog ORM models: Brands, Categories, Products, Variants, Reviews."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.intelligence import PricePrediction, Recommendation
    from app.models.retail import ProductMapping


class Brand(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Manufacturer or product brand."""

    __tablename__ = "brands"

    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    website_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    products: Mapped[list[Product]] = relationship("Product", back_populates="brand")


class Category(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Hierarchical product category."""

    __tablename__ = "categories"

    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )

    parent: Mapped[Category | None] = relationship("Category", remote_side="Category.id")
    products: Mapped[list[Product]] = relationship("Product", back_populates="category")


class Product(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Canonical product entity aggregated across stores."""

    __tablename__ = "products"
    __table_args__ = (Index("ix_products_brand_category", "brand_id", "category_id"),)

    title: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    specs: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    brand_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("brands.id", ondelete="SET NULL"), nullable=True
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )

    brand: Mapped[Brand | None] = relationship("Brand", back_populates="products")
    category: Mapped[Category | None] = relationship("Category", back_populates="products")
    variants: Mapped[list[Variant]] = relationship(
        "Variant", back_populates="product", cascade="all, delete-orphan"
    )
    reviews: Mapped[list[Review]] = relationship(
        "Review", back_populates="product", cascade="all, delete-orphan"
    )
    predictions: Mapped[list[PricePrediction]] = relationship(
        "PricePrediction", back_populates="product", cascade="all, delete-orphan"
    )
    recommendations: Mapped[list[Recommendation]] = relationship(
        "Recommendation", back_populates="product", cascade="all, delete-orphan"
    )


class Variant(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Specific SKU/variant of a canonical product (e.g., color, storage, size)."""

    __tablename__ = "variants"
    __table_args__ = (Index("ix_variants_gtin_mpn", "gtin", "mpn"),)

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sku: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    attributes: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)
    gtin: Mapped[str | None] = mapped_column(String(32), nullable=True)
    mpn: Mapped[str | None] = mapped_column(String(64), nullable=True)
    msrp: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)

    product: Mapped[Product] = relationship("Product", back_populates="variants")
    mappings: Mapped[list[ProductMapping]] = relationship(
        "ProductMapping", back_populates="variant", cascade="all, delete-orphan"
    )


class Review(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Aggregated or user-submitted product review with source attribution."""

    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="rating_range"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    source_name: Mapped[str] = mapped_column(String(80), default="PricePilot", nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_verified_purchase: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    product: Mapped[Product] = relationship("Product", back_populates="reviews")
