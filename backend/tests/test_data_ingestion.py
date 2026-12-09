"""Tests for retail data normalization, validation, and catalog sync persistence."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pricepilot_data.normalization import slugify
from pricepilot_data.providers.base import NormalizedOffer, ProviderError, with_retries
from pricepilot_data.providers.simulated import SimulatedCatalogProvider
from pricepilot_data.validation import validate_offers
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.integrations.catalog_sync import sync_provider_offers
from app.models.catalog import Product
from app.models.retail import PriceHistory, ProductMapping


@pytest.fixture
async def session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        yield db

    await engine.dispose()


def test_slugify_and_validation() -> None:
    assert slugify("  Sony WH-1000XM5 (Black)! ") == "sony-wh-1000xm5-black"

    invalid = NormalizedOffer(
        external_product_id="BAD-1",
        store_name="Store",
        store_slug="store",
        store_domain="store.example.com",
        provider_key="test",
        seller_name="Seller",
        seller_external_id="s1",
        seller_is_official=True,
        product_title="Test",
        product_slug="test",
        brand_name="Brand",
        category_name="Cat",
        variant_sku="SKU-1",
        variant_title="Default",
        currency="USD",
        price=Decimal("-5.00"),
        original_price=None,
        shipping_cost=Decimal("0.00"),
        in_stock=True,
        stock_label="In stock",
        product_url="https://store.example.com/item",
        image_url=None,
        specs={},
        attributes={},
        observed_at=datetime.now(UTC),
        source_attribution="test",
    )
    result = validate_offers([invalid])
    assert len(result.valid) == 0
    assert len(result.rejected_reasons) == 1


async def test_with_retries_recovers_then_fails_exhausted() -> None:
    attempts = 0

    async def flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise RuntimeError("transient error")
        return "ok"

    assert await with_retries(flaky, max_retries=2, base_delay_seconds=0.01) == "ok"

    async def always_fails() -> str:
        raise RuntimeError("down")

    with pytest.raises(ProviderError):
        await with_retries(always_fails, max_retries=1, base_delay_seconds=0.01)


async def test_simulated_provider_sync_persists_products_and_history(
    session: AsyncSession,
) -> None:
    provider = SimulatedCatalogProvider()
    summary = await sync_provider_offers(session, provider)
    assert summary.fetched == 4
    assert summary.valid == 4
    assert summary.rejected == 0
    assert summary.upserted_mappings == 4
    assert summary.history_points_added > 4

    product_count = await session.scalar(select(func.count()).select_from(Product))
    mapping_count = await session.scalar(select(func.count()).select_from(ProductMapping))
    history_count = await session.scalar(select(func.count()).select_from(PriceHistory))
    assert product_count == 3  # Sony XM5 shared across 2 stores + MacBook Air + Dell Monitor
    assert mapping_count == 4
    assert history_count == summary.history_points_added
