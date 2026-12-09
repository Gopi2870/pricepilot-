"""HTTP integration tests for Phase 16 PR #40: production forecasting APIs."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.models.catalog import Brand, Category, Product, Variant
from app.models.retail import PriceHistory, ProductMapping, ProductPrice, Store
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

    async with factory() as seed:
        brand = Brand(name="Apple", slug="apple")
        cat = Category(name="Audio", slug="audio")
        store = Store(
            name="DemoStore",
            slug="demostore",
            domain="demostore.example.com",
            provider_key="demo",
        )
        seed.add_all([brand, cat, store])
        await seed.flush()

        product = Product(
            title="Apple AirPods Pro 2",
            slug="apple-airpods-pro-2",
            brand_id=brand.id,
            category_id=cat.id,
        )
        seed.add(product)
        await seed.flush()

        variant = Variant(
            product_id=product.id, sku="APP2-USB-C", title="USB-C MagSafe"
        )
        seed.add(variant)
        await seed.flush()

        mapping = ProductMapping(
            variant_id=variant.id,
            store_id=store.id,
            external_product_id="APP2-1",
            product_url="https://example.com/app2",
        )
        seed.add(mapping)
        await seed.flush()

        base = datetime(2026, 1, 1, tzinfo=UTC)
        for day in range(25):
            seed.add(
                PriceHistory(
                    mapping_id=mapping.id,
                    price=Decimal(str(round(249.0 - day * 0.6, 2))),
                    observed_at=base + timedelta(days=day),
                    source_attribution="DemoStore",
                )
            )
        seed.add(
            ProductPrice(
                mapping_id=mapping.id,
                price=Decimal("234.00"),
                shipping_cost=Decimal("0.00"),
                in_stock=True,
                observed_at=base + timedelta(days=25),
            )
        )
        await seed.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac, factory

    app.dependency_overrides.clear()
    await engine.dispose()


async def test_phase16_predict_backtest_and_retrain_endpoints(
    client: tuple[AsyncClient, async_sessionmaker[AsyncSession]],
) -> None:
    ac, factory = client

    pred_res = await ac.get(
        "/api/v1/forecasting/products/apple-airpods-pro-2/predict?horizon_days=14"
    )
    assert pred_res.status_code == 200
    pred_body = pred_res.json()
    assert pred_body["horizon_days"] == 14
    assert len(pred_body["daily_trajectory"]) == 14
    assert pred_body["data_quality"]["is_sufficient_for_ml"] is True

    bt_res = await ac.get(
        "/api/v1/forecasting/products/apple-airpods-pro-2/backtest?horizon_days=7"
    )
    assert bt_res.status_code == 200
    bt_body = bt_res.json()
    assert len(bt_body["leaderboard"]) == 4
    assert bt_body["winner_model"] == bt_body["leaderboard"][0]["model_name"]

    reg = await ac.post(
        "/api/v1/auth/register",
        json={
            "email": "mladmin@pricepilot.io",
            "password": "StrongPassword!123",
            "full_name": "ML Admin",
        },
    )
    assert reg.status_code == 201

    async with factory() as session:
        roles = await RoleRepository(session).ensure_default_roles()
        user = await session.scalar(
            select(User).where(User.email == "mladmin@pricepilot.io")
        )
        assert user is not None
        user.role_id = roles["admin"].id
        await session.commit()

    login = await ac.post(
        "/api/v1/auth/login",
        json={"email": "mladmin@pricepilot.io", "password": "StrongPassword!123"},
    )
    token = login.json()["access_token"]

    retrain_res = await ac.post(
        "/api/v1/forecasting/products/apple-airpods-pro-2/retrain?horizon_days=10",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert retrain_res.status_code == 200
    retrain_body = retrain_res.json()
    assert retrain_body["horizon_days"] == 10
    assert retrain_body["model_version"].startswith("v")
