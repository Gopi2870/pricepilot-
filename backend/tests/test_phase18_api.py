"""HTTP integration tests for Phase 18 PR #60: production recommendation APIs."""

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
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
    await engine.dispose()


async def test_phase18_personalized_bundle_and_feedback_endpoints(client: AsyncClient) -> None:
    await client.post("/api/v1/catalog/sync-simulated")

    feed_res = await client.get("/api/v1/recommendations/personalized?limit=4")
    assert feed_res.status_code == 200
    feed_body = feed_res.json()
    assert len(feed_body["recommendations"]) >= 1
    first = feed_body["recommendations"][0]

    bundle_res = await client.post(
        "/api/v1/recommendations/bundle",
        json={"total_budget": "1200.00", "max_items": 3, "one_per_category": True},
    )
    assert bundle_res.status_code == 200
    bundle_body = bundle_res.json()
    assert len(bundle_body["selected_items"]) >= 1
    assert float(bundle_body["total_cost"]) <= 1200.0

    fb_res = await client.post(
        "/api/v1/recommendations/feedback",
        json={
            "product_id": first["product_id"],
            "category": "Audio",
            "brand": "Sony",
            "price": first["price"],
            "action": "click",
            "strategy": feed_body["strategy"],
        },
    )
    assert fb_res.status_code == 200
    assert fb_res.json()["clicks"] >= 1

    metrics_res = await client.get("/api/v1/recommendations/metrics")
    assert metrics_res.status_code == 200
    assert len(metrics_res.json()) >= 1
