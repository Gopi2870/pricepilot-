"""HTTP integration tests for Phase 19 PR #70: production monetization & affiliate APIs."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.models.retail import ProductMapping
from app.models.user import User
from app.repositories.user_repository import RoleRepository
from app.services.monetization.webhooks import sign_webhook_payload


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
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac, factory
    app.dependency_overrides.clear()
    await engine.dispose()


async def test_phase19_monetization_checkout_webhook_links_and_revenue(
    client: tuple[AsyncClient, async_sessionmaker[AsyncSession]],
) -> None:
    ac, factory = client
    await ac.post("/api/v1/catalog/sync-simulated")

    reg = await ac.post(
        "/api/v1/auth/register",
        json={
            "email": "proshopper@pricepilot.io",
            "password": "StrongPassword!123",
            "full_name": "Pro Shopper",
        },
    )
    assert reg.status_code == 201
    shopper_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    ent_res = await ac.get("/api/v1/monetization/entitlements", headers=shopper_headers)
    assert ent_res.status_code == 200
    assert ent_res.json()["plan_tier"] == "free"

    quote_res = await ac.get(
        "/api/v1/monetization/quote?tier=pro&billing_cycle=monthly",
        headers=shopper_headers,
    )
    assert quote_res.status_code == 200
    assert quote_res.json()["trial_days"] == 7

    checkout_res = await ac.post(
        "/api/v1/monetization/checkout",
        headers=shopper_headers,
        json={"plan_tier": "pro", "billing_cycle": "monthly", "idempotency_key": "k1"},
    )
    assert checkout_res.status_code == 200
    assert checkout_res.json()["is_test_mode"] is True

    # Signed webhook verification
    payload = json.dumps(
        {"id": "evt_70_ok", "type": "checkout.session.completed", "data": {"plan": "pro"}}
    ).encode("utf-8")
    sig = sign_webhook_payload(payload, "whsec_pricepilot_dev_secret")
    wh_ok = await ac.post(
        "/api/v1/monetization/webhooks/stripe",
        content=payload,
        headers={"Stripe-Signature": sig, "Content-Type": "application/json"},
    )
    assert wh_ok.status_code == 200
    assert wh_ok.json()["processed"] is True

    wh_bad = await ac.post(
        "/api/v1/monetization/webhooks/stripe",
        content=payload,
        headers={"Stripe-Signature": "t=1,v1=invalid", "Content-Type": "application/json"},
    )
    assert wh_bad.status_code == 400

    # Signed affiliate link generation + admin revenue analytics
    async with factory() as session:
        mapping = await session.scalar(select(ProductMapping).limit(1))
        assert mapping is not None
        mapping_id = mapping.id

        roles = await RoleRepository(session).ensure_default_roles()
        user = await session.scalar(
            select(User).where(User.email == "proshopper@pricepilot.io")
        )
        assert user is not None
        user.role_id = roles["admin"].id
        await session.commit()

    link_res = await ac.post(
        f"/api/v1/monetization/affiliates/link/{mapping_id}",
        headers=shopper_headers,
    )
    assert link_res.status_code == 200
    assert len(link_res.json()["signature"]) == 32

    login = await ac.post(
        "/api/v1/auth/login",
        json={"email": "proshopper@pricepilot.io", "password": "StrongPassword!123"},
    )
    admin_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    rev_res = await ac.get("/api/v1/monetization/analytics/revenue", headers=admin_headers)
    assert rev_res.status_code == 200
    assert rev_res.json()["total_clicks"] >= 1
