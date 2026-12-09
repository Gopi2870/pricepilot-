"""HTTP integration tests for PricePilot authentication and profile API endpoints."""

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
    """Provide an HTTP client backed by an isolated in-memory SQLite database."""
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


async def test_register_login_refresh_profile_and_logout_flow(client: AsyncClient) -> None:
    register_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "maya@example.com",
            "password": "StrongPassword!2026",
            "full_name": "Maya Chen",
        },
    )
    assert register_res.status_code == 201
    reg_data = register_res.json()
    assert reg_data["user"]["email"] == "maya@example.com"
    assert reg_data["user"]["role"] == "shopper"
    access_token = reg_data["access_token"]
    refresh_token = reg_data["refresh_token"]

    # Duplicate registration must return 409
    dup_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "maya@example.com",
            "password": "StrongPassword!2026",
            "full_name": "Maya Chen",
        },
    )
    assert dup_res.status_code == 409

    # Fetch profile
    me_res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Maya Chen"

    # Update profile
    patch_res = await client.patch(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"full_name": "Maya Lin", "preferred_currency": "EUR"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["full_name"] == "Maya Lin"
    assert patch_res.json()["preferred_currency"] == "EUR"

    # RBAC blocks non-admin from admin-ping
    admin_res = await client.get(
        "/api/v1/auth/admin-ping",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert admin_res.status_code == 403

    # Refresh token rotation
    refresh_res = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_res.status_code == 200
    new_refresh = refresh_res.json()["refresh_token"]
    new_access = refresh_res.json()["access_token"]
    assert new_refresh != refresh_token

    # Reusing rotated refresh token must fail
    reuse_res = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert reuse_res.status_code == 401

    # Logout revokes new refresh token
    logout_res = await client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {new_access}"},
        json={"refresh_token": new_refresh},
    )
    assert logout_res.status_code == 200
    post_logout_refresh = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_refresh},
    )
    assert post_logout_refresh.status_code == 401


async def test_password_reset_flow(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "sam@example.com",
            "password": "OldPassword!1",
            "full_name": "Sam Patel",
        },
    )

    reset_req = await client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "sam@example.com"},
    )
    assert reset_req.status_code == 200
    debug_token = reset_req.json()["debug_token"]
    assert debug_token is not None

    confirm_res = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": debug_token, "new_password": "NewPassword!2026"},
    )
    assert confirm_res.status_code == 200

    # Old password fails, new password succeeds
    old_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "sam@example.com", "password": "OldPassword!1"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "sam@example.com", "password": "NewPassword!2026"},
    )
    assert new_login.status_code == 200
