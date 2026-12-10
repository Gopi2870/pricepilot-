"""Integration tests for Phase 20 data pipeline API endpoints."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1 import pipelines as pipelines_api
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.models.user import User
from app.repositories.user_repository import RoleRepository


@pytest.fixture
async def client() -> AsyncIterator[tuple[AsyncClient, async_sessionmaker[AsyncSession]]]:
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
        yield http_client, factory

    app.dependency_overrides.clear()
    await engine.dispose()


async def test_pipeline_ingest_health_and_dlq_replay_endpoints(
    client: tuple[AsyncClient, async_sessionmaker[AsyncSession]],
) -> None:
    http, factory = client
    pipelines_api._DLQ._entries.clear()
    pipelines_api._FRESHNESS_MONITOR._runs.clear()
    pipelines_api._FRESHNESS_MONITOR._slas.clear()

    reg = await http.post(
        "/api/v1/auth/register",
        json={
            "email": "pipeline-ops@example.com",
            "password": "StrongPassword!123",
            "full_name": "Pipeline Ops",
        },
    )
    shopper_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    forbidden = await http.get("/api/v1/pipelines/health", headers=shopper_headers)
    assert forbidden.status_code == 403

    async with factory() as session:
        roles = await RoleRepository(session).ensure_default_roles()
        user = await session.scalar(select(User).where(User.email == "pipeline-ops@example.com"))
        assert user is not None
        user.role_id = roles["admin"].id
        await session.commit()

    login = await http.post(
        "/api/v1/auth/login",
        json={"email": "pipeline-ops@example.com", "password": "StrongPassword!123"},
    )
    admin_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    feed_payload = json.dumps(
        [
            {
                "external_id": "sku-api-1",
                "title": "USB-C Dock",
                "price": "120.00",
                "currency": "USD",
                "url": "https://example.com/sku-api-1",
            },
            {
                "external_id": "",
                "title": "Missing ID",
                "price": "10.00",
                "currency": "USD",
                "url": "https://example.com/missing",
            },
        ]
    )

    ingest = await http.post(
        "/api/v1/pipelines/ingest",
        headers=admin_headers,
        json={
            "provider": "mock-feed",
            "feed_format": "json",
            "raw_content": feed_payload,
            "target_currency": "USD",
        },
    )
    assert ingest.status_code == 200
    body = ingest.json()
    assert body["validated_count"] == 1
    assert body["dead_lettered_count"] == 1
    assert body["snapshot_written"] == 1

    health = await http.get("/api/v1/pipelines/health", headers=admin_headers)
    assert health.status_code == 200
    health_body = health.json()
    assert health_body["total_providers"] == 1
    assert health_body["dlq_stats"]["pending"] == 1

    replay = await http.post("/api/v1/pipelines/dlq/replay", headers=admin_headers)
    assert replay.status_code == 200
    assert replay.json()["attempted"] == 1
