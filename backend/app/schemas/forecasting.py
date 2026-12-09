"""Pydantic schemas for Phase 16 production AI price prediction APIs."""

from __future__ import annotations

import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class DataQualityOut(BaseModel):
    """Diagnostics for prepared historical price time series."""

    raw_count: int
    clean_count: int
    missing_days_filled: int
    outliers_clipped: int
    coverage_ratio: float
    is_sufficient_for_ml: bool
    warnings: list[str] = Field(default_factory=list)


class ModelBenchmarkOut(BaseModel):
    """Walk-forward evaluation entry for a single candidate forecaster."""

    model_name: str
    mae: float
    rmse: float
    mape: float
    smape: float
    directional_accuracy: float
    folds_evaluated: int


class AdvancedForecastOut(BaseModel):
    """Detailed multi-model ensemble forecast with data quality and feature drivers."""

    product_id: uuid.UUID
    product_slug: str
    product_title: str
    horizon_days: int
    predicted_price: Decimal
    lower_bound: Decimal
    upper_bound: Decimal
    confidence_score: float
    recommendation_action: str
    explanation: str
    algorithm: str
    model_version: str
    daily_trajectory: list[float]
    data_quality: DataQualityOut
    seasonal_strength: float
    feature_importances: dict[str, float] = Field(default_factory=dict)


class ProductBacktestOut(BaseModel):
    """Walk-forward model comparison leaderboard for a product."""

    product_slug: str
    horizon_days: int
    winner_model: str
    leaderboard: list[ModelBenchmarkOut]
