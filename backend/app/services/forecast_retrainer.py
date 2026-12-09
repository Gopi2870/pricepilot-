"""Backend persistence service for forecast retraining and model versioning."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.forecasting.retraining import RetrainingOutcome, run_retraining_pipeline
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Product
from app.models.intelligence import AIModelVersion, PricePrediction

DEFAULT_MODEL_NAME = "pricepilot-price-forecaster"


async def retrain_and_persist_forecast(
    db: AsyncSession,
    product: Product,
    history: Sequence[PricePoint],
    *,
    horizon_days: int = 14,
    model_name: str = DEFAULT_MODEL_NAME,
    version_tag: str | None = None,
) -> tuple[AIModelVersion, PricePrediction, RetrainingOutcome]:
    """Run the retraining pipeline, register AIModelVersion, and persist PricePrediction."""
    stmt = (
        select(AIModelVersion)
        .where(AIModelVersion.model_name == model_name, AIModelVersion.is_active.is_(True))
        .order_by(AIModelVersion.trained_at.desc())
        .limit(1)
    )
    active_version = (await db.execute(stmt)).scalar_one_or_none()
    previous_rmse: float | None = None
    if active_version and isinstance(active_version.metrics, dict):
        raw_rmse = active_version.metrics.get("rmse")
        if isinstance(raw_rmse, (int, float)):
            previous_rmse = float(raw_rmse)

    outcome = run_retraining_pipeline(
        history,
        horizon_days=horizon_days,
        previous_best_rmse=previous_rmse,
        version_tag=version_tag,
    )

    if outcome.promoted:
        await db.execute(
            update(AIModelVersion)
            .where(AIModelVersion.model_name == model_name, AIModelVersion.is_active.is_(True))
            .values(is_active=False)
        )

    model_version = AIModelVersion(
        model_name=model_name,
        version=outcome.version,
        algorithm=outcome.algorithm,
        metrics=dict(outcome.metrics),
        artifact_path=f"models/{model_name}/{outcome.version}.json",
        is_active=outcome.promoted,
        trained_at=outcome.trained_at,
    )
    db.add(model_version)
    await db.flush()

    target_date = datetime.now(UTC) + timedelta(days=horizon_days)
    prediction = PricePrediction(
        product_id=product.id,
        model_version_id=model_version.id,
        horizon_days=horizon_days,
        predicted_price=Decimal(str(round(outcome.forecast_predictions[-1], 2))),
        lower_bound=outcome.lower_bound,
        upper_bound=outcome.upper_bound,
        confidence_score=Decimal(str(round(outcome.confidence_score, 3))),
        recommendation_action=outcome.recommendation_action,
        explanation=outcome.explanation,
        predicted_for_date=target_date,
    )
    db.add(prediction)
    await db.flush()

    return model_version, prediction, outcome
