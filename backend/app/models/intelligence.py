"""AI model registry, price prediction, and recommendation ORM models."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.catalog import Product


class AIModelVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Registered ML model version with evaluation metrics."""

    __tablename__ = "ai_model_versions"

    model_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    metrics: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)
    artifact_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    predictions: Mapped[list[PricePrediction]] = relationship(
        "PricePrediction", back_populates="model_version"
    )


class PricePrediction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Forecasted future price and purchase-timing recommendation for a product."""

    __tablename__ = "price_predictions"
    __table_args__ = (Index("ix_price_predictions_product_horizon", "product_id", "horizon_days"),)

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    model_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ai_model_versions.id", ondelete="SET NULL"), nullable=True
    )
    horizon_days: Mapped[int] = mapped_column(nullable=False)
    predicted_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    lower_bound: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    upper_bound: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
    recommendation_action: Mapped[str] = mapped_column(String(32), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    predicted_for_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    product: Mapped[Product] = relationship("Product", back_populates="predictions")
    model_version: Mapped[AIModelVersion | None] = relationship(
        "AIModelVersion", back_populates="predictions"
    )


class Recommendation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Personalized or hybrid product recommendation with explainability."""

    __tablename__ = "recommendations"
    __table_args__ = (Index("ix_recommendations_user_score", "user_id", "score"),)

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    strategy: Mapped[str] = mapped_column(String(48), nullable=False)
    score: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)

    product: Mapped[Product] = relationship("Product", back_populates="recommendations")
