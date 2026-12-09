"""Tests for Phase 16 PR #39: retraining pipeline and DB model versioning."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.forecasting.retraining import run_retraining_pipeline
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.models.catalog import Brand, Category, Product
from app.services.forecast_retrainer import retrain_and_persist_forecast


def test_run_retraining_pipeline_selects_champion_and_promotes() -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    history = [
        PricePoint(
            observed_at=base + timedelta(days=i),
            price=220.0 - 0.5 * i + (2.0 if i % 7 == 0 else 0.0),
        )
        for i in range(24)
    ]

    outcome = run_retraining_pipeline(history, horizon_days=14, version_tag="v1.0.0")
    assert outcome.version == "v1.0.0"
    assert outcome.promoted is True
    assert outcome.samples_used == 24
    assert len(outcome.forecast_predictions) == 14
    assert "rmse" in outcome.metrics

    # Challenger with unrealistically tight previous RMSE should not be promoted
    rejected = run_retraining_pipeline(
        history,
        horizon_days=14,
        previous_best_rmse=0.0001,
        version_tag="v1.0.1",
    )
    assert rejected.promoted is False


async def test_retrain_and_persist_forecast_registers_version_and_prediction() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        brand = Brand(name="Sony", slug="sony")
        category = Category(name="Headphones", slug="headphones")
        session.add_all([brand, category])
        await session.flush()

        product = Product(
            title="Sony WH-1000XM5",
            slug="sony-wh-1000xm5",
            brand_id=brand.id,
            category_id=category.id,
        )
        session.add(product)
        await session.flush()

        base = datetime(2026, 2, 1, tzinfo=UTC)
        history = [
            PricePoint(observed_at=base + timedelta(days=i), price=350.0 - i * 0.7)
            for i in range(22)
        ]

        model_ver, pred, outcome = await retrain_and_persist_forecast(
            session,
            product,
            history,
            horizon_days=10,
            version_tag="v2026.12.09",
        )
        assert model_ver.is_active is True
        assert model_ver.version == "v2026.12.09"
        assert pred.product_id == product.id
        assert pred.model_version_id == model_ver.id
        assert pred.horizon_days == 10
        assert outcome.samples_used == 22

    await engine.dispose()
