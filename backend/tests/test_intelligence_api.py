"""Unit and HTTP integration tests for AI forecasting and discount intelligence."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from pricepilot_ai import (
    PricePoint,
    analyze_discount,
    evaluate_forecast_accuracy,
    forecast_price,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db_session
from app.main import app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def _override_db() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db_session] = _override_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http_client:
        yield http_client

    app.dependency_overrides.clear()
    await engine.dispose()


def test_forecaster_and_evaluation_metrics() -> None:
    now = datetime.now(UTC)
    history = [
        PricePoint(observed_at=now - timedelta(days=30 - i * 3), price=400.0 - i * 6.0)
        for i in range(10)
    ]
    result = forecast_price(history, horizon_days=14)
    assert result.predicted_price > Decimal("0")
    assert result.lower_bound <= result.predicted_price <= result.upper_bound
    assert 0.4 <= result.confidence_score <= 0.95
    assert result.algorithm == "rf_gbr_ensemble_v1"

    metrics = evaluate_forecast_accuracy([100.0, 200.0], [105.0, 195.0])
    assert metrics["mae"] == 5.0


def test_discount_analyzer_flags_inflated_list_price() -> None:
    history = [Decimal("350.00"), Decimal("345.00"), Decimal("355.00"), Decimal("340.00")]
    inflated = analyze_discount(
        current_price=Decimal("349.00"),
        original_price=Decimal("599.00"),
        historical_prices=history,
    )
    assert inflated.suspicious_list_inflation is True
    assert inflated.is_genuine_deal is False

    genuine = analyze_discount(
        current_price=Decimal("299.00"),
        original_price=Decimal("399.00"),
        historical_prices=history,
    )
    assert genuine.is_genuine_deal is True
    assert genuine.genuine_score >= 65


async def test_intelligence_forecast_and_deals_endpoints(client: AsyncClient) -> None:
    await client.post("/api/v1/catalog/sync-simulated")

    forecast_res = await client.get(
        "/api/v1/intelligence/products/sony-wh-1000xm5/forecast?horizon_days=14"
    )
    assert forecast_res.status_code == 200
    data = forecast_res.json()
    assert data["product_slug"] == "sony-wh-1000xm5"
    assert data["discount_assessment"]["is_genuine_deal"] is True

    deals_res = await client.get("/api/v1/intelligence/deals")
    assert deals_res.status_code == 200
    deals = deals_res.json()
    assert len(deals) == 3
    assert deals[0]["genuine_score"] >= deals[-1]["genuine_score"]
