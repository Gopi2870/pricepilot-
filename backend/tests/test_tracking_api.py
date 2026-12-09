"""HTTP integration tests for price alerts, wishlists, and notification triggers."""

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


async def test_wishlist_alerts_and_notification_trigger_flow(client: AsyncClient) -> None:
    await client.post("/api/v1/catalog/sync-simulated")

    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "tracker@example.com",
            "password": "StrongPassword!123",
            "full_name": "Taylor Brooks",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    detail = await client.get("/api/v1/catalog/products/sony-wh-1000xm5")
    variant_id = detail.json()["variants"][0]["id"]

    # Add to wishlist
    wish_add = await client.post(
        "/api/v1/tracking/wishlists/items",
        headers=headers,
        json={"variant_id": variant_id, "notes": "Waiting for holiday drop"},
    )
    assert wish_add.status_code == 201
    item_id = wish_add.json()["id"]

    wishlist = await client.get("/api/v1/tracking/wishlists", headers=headers)
    assert len(wishlist.json()["items"]) == 1

    # Create alert with target above current $328.00 so evaluation triggers
    alert_res = await client.post(
        "/api/v1/tracking/alerts",
        headers=headers,
        json={"variant_id": variant_id, "target_price": "340.00"},
    )
    assert alert_res.status_code == 201
    alert_id = alert_res.json()["id"]

    eval_res = await client.post("/api/v1/tracking/alerts/evaluate", headers=headers)
    assert eval_res.status_code == 200
    assert eval_res.json()["evaluated"] == 1
    assert eval_res.json()["triggered"] == 1

    notifs = await client.get("/api/v1/tracking/notifications", headers=headers)
    assert notifs.status_code == 200
    assert len(notifs.json()) == 1
    notif_id = notifs.json()[0]["id"]
    assert notifs.json()[0]["is_read"] is False

    read_res = await client.post(
        f"/api/v1/tracking/notifications/{notif_id}/read",
        headers=headers,
    )
    assert read_res.status_code == 200
    assert read_res.json()["is_read"] is True

    # Clean up alert and wishlist item
    del_alert = await client.delete(f"/api/v1/tracking/alerts/{alert_id}", headers=headers)
    assert del_alert.status_code == 200
    del_wish = await client.delete(f"/api/v1/tracking/wishlists/items/{item_id}", headers=headers)
    assert del_wish.status_code == 200
