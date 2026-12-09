"""Unit and HTTP integration tests for hybrid recommendations and shopping assistant."""

from __future__ import annotations

from collections.abc import AsyncIterator
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from pricepilot_ai import parse_shopping_query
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


def test_parse_shopping_query_extracts_budget_and_intent() -> None:
    parsed = parse_shopping_query("Find me wireless headphones under $400")
    assert parsed.max_budget == Decimal("400")
    assert parsed.intent == "discover"

    cmp_parsed = parse_shopping_query("Compare laptops below 1000")
    assert cmp_parsed.max_budget == Decimal("1000")
    assert cmp_parsed.intent == "compare"


async def test_assistant_recommendations_and_chat_endpoints(client: AsyncClient) -> None:
    await client.post("/api/v1/catalog/sync-simulated")

    rec_res = await client.get("/api/v1/assistant/recommendations?max_budget=500")
    assert rec_res.status_code == 200
    recs = rec_res.json()
    assert len(recs) >= 1
    assert all(Decimal(r["price"]) <= Decimal("500") for r in recs)

    chat_res = await client.post(
        "/api/v1/assistant/chat",
        json={"message": "Looking for noise canceling headphones under $400"},
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["parsed_budget"] == "400"
    assert chat_data["recommendations"][0]["slug"] == "sony-wh-1000xm5"
