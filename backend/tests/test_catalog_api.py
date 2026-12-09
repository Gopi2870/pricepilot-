"""HTTP integration tests for product discovery, filtering, and multi-store comparison."""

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


async def test_catalog_sync_search_detail_and_compare(client: AsyncClient) -> None:
    sync_res = await client.post("/api/v1/catalog/sync-simulated")
    assert sync_res.status_code == 200
    assert sync_res.json()["upserted_mappings"] == 4

    # Search all products
    list_res = await client.get("/api/v1/catalog/products?sort_by=price_asc")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] == 3
    assert list_data["items"][0]["slug"] == "sony-wh-1000xm5"
    assert list_data["items"][0]["store_count"] == 2
    assert list_data["items"][0]["is_simulated"] is True

    # Filter by brand
    brand_res = await client.get("/api/v1/catalog/products?brand=apple")
    assert brand_res.status_code == 200
    assert brand_res.json()["total"] == 1
    assert brand_res.json()["items"][0]["slug"] == "apple-macbook-air-13-m3"

    # Product detail with multi-store offers & history
    detail_res = await client.get("/api/v1/catalog/products/sony-wh-1000xm5")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert len(detail["variants"][0]["offers"]) == 2
    # Cheapest offer ($328.00) must come first
    assert detail["variants"][0]["offers"][0]["price"] == "328.00"
    assert len(detail["price_history"]) > 0
    assert detail["historical_lowest_price"] is not None

    # Side-by-side comparison
    cmp_res = await client.get(
        "/api/v1/catalog/compare?slugs=sony-wh-1000xm5,apple-macbook-air-13-m3"
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["products"]) == 2
