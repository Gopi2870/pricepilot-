"""HTTP integration tests for Phase 15 product-intelligence endpoints."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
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


async def test_product_insights_and_compare_matrix_endpoints(client: AsyncClient) -> None:
    await client.post("/api/v1/catalog/sync-simulated")

    insights_res = await client.get(
        "/api/v1/product-intelligence/products/sony-wh-1000xm5/insights"
    )
    assert insights_res.status_code == 200
    insights = insights_res.json()
    assert insights["product_slug"] == "sony-wh-1000xm5"
    assert insights["value_score"]["overall_score"] >= 60
    assert insights["trend"]["direction"] in {"falling", "stable", "rising"}
    assert "WH-1000XM5" in insights["model_numbers"]

    matrix_res = await client.get(
        "/api/v1/product-intelligence/compare-matrix?slugs=sony-wh-1000xm5,apple-macbook-air-13-m3"
    )
    assert matrix_res.status_code == 200
    matrix = matrix_res.json()
    assert matrix["cheapest_slug"] == "sony-wh-1000xm5"
    assert len(matrix["spec_rows"]) > 0
