"""Pydantic schemas for Phase 15 Product Intelligence API endpoints."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel


class ValueScoreOut(BaseModel):
    overall_score: int
    price_competitiveness: float
    historical_low_proximity: float
    store_trust_component: float
    review_component: float
    tier: str
    explanation: str


class PriceTrendOut(BaseModel):
    direction: str
    ma_7d: Decimal | None = None
    ma_30d: Decimal | None = None
    ma_90d: Decimal | None = None
    volatility_percent: float
    slope_per_observation: float
    support_low: Decimal | None = None
    resistance_high: Decimal | None = None
    summary: str


class ProductInsightsOut(BaseModel):
    product_slug: str
    canonical_title: str
    model_numbers: list[str]
    extracted_specs: dict[str, object]
    value_score: ValueScoreOut | None = None
    trend: PriceTrendOut


class SpecRowOut(BaseModel):
    spec_key: str
    values_by_slug: dict[str, object]
    differs: bool
    winner_slug: str | None = None


class ComparableProductOut(BaseModel):
    slug: str
    title: str
    brand: str
    price: Decimal
    specs: dict[str, object]


class CompareMatrixOut(BaseModel):
    products: list[ComparableProductOut]
    cheapest_slug: str | None = None
    spec_rows: list[SpecRowOut]
    summary: str
