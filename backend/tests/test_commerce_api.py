"""HTTP integration tests for premium subscriptions and affiliate attribution."""

from __future__ import annotations

from collections.abc import AsyncIterator
from decimal import Decimal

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


async def test_subscription_upgrade_and_affiliate_attribution(
    client: tuple[AsyncClient, async_sessionmaker[AsyncSession]],
) -> None:
    http, factory = client
    await http.post("/api/v1/catalog/sync-simulated")

    plans_res = await http.get("/api/v1/commerce/plans")
    assert plans_res.status_code == 200
    assert len(plans_res.json()) == 2

    reg = await http.post(
        "/api/v1/auth/register",
        json={
            "email": "pro@example.com",
            "password": "StrongPassword!123",
            "full_name": "Pro Shopper",
        },
    )
    assert reg.status_code == 201
    shopper_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Default free subscription
    sub_res = await http.get("/api/v1/commerce/subscription", headers=shopper_headers)
    assert sub_res.status_code == 200
    assert sub_res.json()["plan_tier"] == "free"

    # Upgrade to premium
    up_res = await http.post(
        "/api/v1/commerce/subscription/checkout",
        headers=shopper_headers,
        json={"plan_tier": "premium", "billing_cycle": "monthly"},
    )
    assert up_res.status_code == 200
    assert up_res.json()["subscription"]["plan_tier"] == "premium"
    assert Decimal(up_res.json()["amount_charged"]) == Decimal("9.00")

    # Affiliate click tracking
    detail = await http.get("/api/v1/catalog/products/sony-wh-1000xm5")
    mapping_id = detail.json()["variants"][0]["offers"][0]["mapping_id"]

    click_res = await http.post(
        f"/api/v1/commerce/affiliates/click/{mapping_id}",
        headers=shopper_headers,
    )
    assert click_res.status_code == 200
    tracking_code = click_res.json()["tracking_code"]
    assert "pp_ref=" in click_res.json()["outbound_url"]

    # Promote user to admin for conversion & analytics verification
    async with factory() as session:
        roles = await RoleRepository(session).ensure_default_roles()
        user = await session.scalar(select(User).where(User.email == "pro@example.com"))
        assert user is not None
        user.role_id = roles["admin"].id
        await session.commit()

    login_admin = await http.post(
        "/api/v1/auth/login",
        json={"email": "pro@example.com", "password": "StrongPassword!123"},
    )
    admin_headers = {"Authorization": f"Bearer {login_admin.json()['access_token']}"}

    conv_res = await http.post(
        "/api/v1/commerce/affiliates/conversions",
        headers=admin_headers,
        json={
            "tracking_code": tracking_code,
            "order_value": "328.00",
            "commission_amount": "16.40",
        },
    )
    assert conv_res.status_code == 201

    analytics_res = await http.get("/api/v1/commerce/affiliates/analytics", headers=admin_headers)
    assert analytics_res.status_code == 200
    analytics = analytics_res.json()
    assert analytics["total_clicks"] == 1
    assert analytics["total_conversions"] == 1
    assert Decimal(analytics["total_commission"]) == Decimal("16.40")
