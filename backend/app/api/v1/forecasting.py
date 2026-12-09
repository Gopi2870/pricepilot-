"""Production AI price forecasting, backtesting, and retraining API endpoints."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pricepilot_ai.forecasting.data_prep import prepare_price_history
from pricepilot_ai.forecasting.evaluation import walk_forward_backtest
from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.forecasting.retraining import run_retraining_pipeline
from pricepilot_ai.forecasting.rf_model import RandomForestPriceForecaster
from pricepilot_ai.forecasting.timeseries_model import decompose_additive_series
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import require_roles
from app.db.session import get_db_session
from app.models.catalog import Product, Variant
from app.models.retail import ProductMapping
from app.models.user import User
from app.schemas.forecasting import (
    AdvancedForecastOut,
    DataQualityOut,
    ModelBenchmarkOut,
    ProductBacktestOut,
)
from app.services.forecast_retrainer import retrain_and_persist_forecast

router = APIRouter(prefix="/forecasting", tags=["forecasting"])


async def _load_product_with_history(
    session: AsyncSession, slug: str
) -> tuple[Product, list[PricePoint]]:
    stmt = (
        select(Product)
        .where(Product.slug == slug)
        .options(
            selectinload(Product.variants)
            .selectinload(Variant.mappings)
            .selectinload(ProductMapping.current_price),
            selectinload(Product.variants)
            .selectinload(Variant.mappings)
            .selectinload(ProductMapping.price_history),
        )
    )
    product = (await session.execute(stmt)).scalar_one_or_none()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found."
        )

    history: list[PricePoint] = []
    for variant in product.variants:
        for mapping in variant.mappings:
            for item in mapping.price_history:
                history.append(
                    PricePoint(observed_at=item.observed_at, price=float(item.price))
                )
    if not history:
        for variant in product.variants:
            for mapping in variant.mappings:
                if mapping.current_price is not None:
                    history.append(
                        PricePoint(
                            observed_at=mapping.current_price.updated_at,
                            price=float(mapping.current_price.price),
                        )
                    )
    return product, history


@router.get("/products/{slug}/predict", response_model=AdvancedForecastOut)
async def get_advanced_product_forecast(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    horizon_days: Annotated[int, Query(ge=1, le=60)] = 14,
) -> AdvancedForecastOut:
    """Return multi-model ensemble forecast, trajectory, data quality, and feature drivers."""
    product, history = await _load_product_with_history(session, slug)
    if not history:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="We haven't collected enough price history for this product yet.",
        )

    prepared = prepare_price_history(history, min_points_for_ml=14)
    outcome = run_retraining_pipeline(history, horizon_days=horizon_days)
    decomp = decompose_additive_series(
        [p.price for p in prepared.points], period=7
    )

    importances: dict[str, float] = {}
    if len(prepared.points) >= 6:
        rf = RandomForestPriceForecaster(n_estimators=30, max_depth=5)
        rf.fit(prepared.points)
        importances = rf.feature_importances()

    return AdvancedForecastOut(
        product_id=product.id,
        product_slug=product.slug,
        product_title=product.title,
        horizon_days=horizon_days,
        predicted_price=Decimal(str(round(outcome.forecast_predictions[-1], 2))),
        lower_bound=outcome.lower_bound,
        upper_bound=outcome.upper_bound,
        confidence_score=outcome.confidence_score,
        recommendation_action=outcome.recommendation_action,
        explanation=outcome.explanation,
        algorithm=outcome.algorithm,
        model_version=outcome.version,
        daily_trajectory=outcome.forecast_predictions,
        data_quality=DataQualityOut(
            raw_count=prepared.quality.raw_count,
            clean_count=prepared.quality.clean_count,
            missing_days_filled=prepared.quality.missing_days_filled,
            outliers_clipped=prepared.quality.outliers_clipped,
            coverage_ratio=prepared.quality.coverage_ratio,
            is_sufficient_for_ml=prepared.quality.is_sufficient_for_ml,
            warnings=prepared.quality.warnings,
        ),
        seasonal_strength=decomp.seasonal_strength,
        feature_importances=importances,
    )


@router.get("/products/{slug}/backtest", response_model=ProductBacktestOut)
async def backtest_product_models(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    horizon_days: Annotated[int, Query(ge=3, le=14)] = 7,
) -> ProductBacktestOut:
    """Benchmark candidate forecasting models on the product's prepared price history."""
    _product, history = await _load_product_with_history(session, slug)
    prepared = prepare_price_history(history, min_points_for_ml=14)
    if len(prepared.points) < 14 + horizon_days:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="We haven't collected enough price history to run walk-forward backtesting yet.",
        )

    report = walk_forward_backtest(
        prepared.points,
        horizon_days=horizon_days,
        min_train_size=14,
        step_size=3,
    )
    return ProductBacktestOut(
        product_slug=slug,
        horizon_days=horizon_days,
        winner_model=report.winner_model,
        leaderboard=[
            ModelBenchmarkOut(
                model_name=entry.model_name,
                mae=entry.metrics.mae,
                rmse=entry.metrics.rmse,
                mape=entry.metrics.mape,
                smape=entry.metrics.smape,
                directional_accuracy=entry.metrics.directional_accuracy,
                folds_evaluated=entry.folds_evaluated,
            )
            for entry in report.leaderboard
        ],
    )


@router.post("/products/{slug}/retrain", response_model=AdvancedForecastOut)
async def trigger_product_retrain(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _admin: Annotated[User, Depends(require_roles("admin"))],
    horizon_days: Annotated[int, Query(ge=1, le=60)] = 14,
) -> AdvancedForecastOut:
    """Trigger champion/challenger retraining and persist AIModelVersion & PricePrediction."""
    product, history = await _load_product_with_history(session, slug)
    if not history:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Cannot retrain without price history.",
        )

    prepared = prepare_price_history(history, min_points_for_ml=14)
    model_ver, pred, outcome = await retrain_and_persist_forecast(
        session,
        product,
        history,
        horizon_days=horizon_days,
    )
    decomp = decompose_additive_series(
        [p.price for p in prepared.points], period=7
    )

    return AdvancedForecastOut(
        product_id=product.id,
        product_slug=product.slug,
        product_title=product.title,
        horizon_days=horizon_days,
        predicted_price=pred.predicted_price,
        lower_bound=pred.lower_bound,
        upper_bound=pred.upper_bound,
        confidence_score=float(pred.confidence_score),
        recommendation_action=pred.recommendation_action,
        explanation=pred.explanation,
        algorithm=model_ver.algorithm,
        model_version=model_ver.version,
        daily_trajectory=outcome.forecast_predictions,
        data_quality=DataQualityOut(
            raw_count=prepared.quality.raw_count,
            clean_count=prepared.quality.clean_count,
            missing_days_filled=prepared.quality.missing_days_filled,
            outliers_clipped=prepared.quality.outliers_clipped,
            coverage_ratio=prepared.quality.coverage_ratio,
            is_sufficient_for_ml=prepared.quality.is_sufficient_for_ml,
            warnings=prepared.quality.warnings,
        ),
        seasonal_strength=decomp.seasonal_strength,
        feature_importances={},
    )
