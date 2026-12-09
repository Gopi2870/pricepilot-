"""HTTP integration tests for protected administration and analytics endpoints."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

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


async def test_admin_overview_users_stores_and_audit_logs(
    client: tuple[AsyncClient, async_sessionmaker[AsyncSession]],
) -> None:
    http, factory = client
    await http.post("/api/v1/catalog/sync-simulated")

    reg = await http.post(
        "/api/v1/auth/register",
        json={
            "email": "ops@example.com",
            "password": "StrongPassword!123",
            "full_name": "Ops Admin",
        },
    )
    shopper_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert (await http.get("/api/v1/admin/overview", headers=shopper_headers)).status_code == 403

    async with factory() as session:
        roles = await RoleRepository(session).ensure_default_roles()
        user = await session.scalar(select(User).where(User.email == "ops@example.com"))
        assert user is not None
        user.role_id = roles["admin"].id
        await session.commit()

    login = await http.post(
        "/api/v1/auth/login",
        json={"email": "ops@example.com", "password": "StrongPassword!123"},
    )
    admin_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    overview = await http.get("/api/v1/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["total_products"] == 3
    assert overview.json()["total_stores"] == 4

    stores = await http.get("/api/v1/admin/stores", headers=admin_headers)
    assert stores.status_code == 200
    store_id = stores.json()[0]["id"]

    toggled = await http.patch(
        f"/api/v1/admin/stores/{store_id}",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert toggled.status_code == 200
    assert toggled.json()["is_active"] is False

    logs = await http.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert any(entry["action"] == "admin.store_update" for entry in logs.json())
