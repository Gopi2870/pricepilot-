"""Pydantic schemas for AI price forecasting and discount intelligence."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class DiscountAssessmentOut(BaseModel):
    genuine_score: int
    is_genuine_deal: bool
    suspicious_list_inflation: bool
    savings_vs_median: Decimal
    verdict: str


class PriceForecastOut(BaseModel):
    product_id: uuid.UUID
    product_slug: str
    product_title: str
    current_best_price: Decimal | None = None
    horizon_days: int
    predicted_price: Decimal
    lower_bound: Decimal
    upper_bound: Decimal
    confidence_score: float
    recommendation_action: str
    explanation: str
    algorithm: str
    predicted_for_date: datetime
    discount_assessment: DiscountAssessmentOut


class RankedDealOut(BaseModel):
    product_id: uuid.UUID
    product_slug: str
    product_title: str
    brand_name: str | None = None
    category_name: str | None = None
    current_best_price: Decimal
    original_price: Decimal | None = None
    genuine_score: int
    is_genuine_deal: bool
    suspicious_list_inflation: bool
    savings_vs_median: Decimal
    verdict: str
    is_simulated: bool
