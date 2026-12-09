"""Integration tests for Phase 15 CrossStoreMapper service."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pricepilot_data.providers.base import NormalizedOffer
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.models.catalog import Brand, Category, Product, Variant
from app.services.cross_store_mapper import CrossStoreMapper


@pytest.fixture
async def session() -> AsyncSession:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        yield db

    await engine.dispose()


def _make_offer(
    *,
    title: str,
    variant_title: str,
    gtin: str | None = None,
    attributes: dict[str, object] | None = None,
) -> NormalizedOffer:
    return NormalizedOffer(
        external_product_id="EXT-1",
        store_name="Partner Store",
        store_slug="partner",
        store_domain="partner.example.com",
        provider_key="partner_api",
        seller_name="Partner Official",
        seller_external_id="p1",
        seller_is_official=True,
        product_title=title,
        product_slug="partner-item",
        brand_name="Apple Inc.",
        category_name="Laptops",
        variant_sku="PARTNER-MBA-16-256",
        variant_title=variant_title,
        currency="USD",
        price=Decimal("949.00"),
        original_price=Decimal("1099.00"),
        shipping_cost=Decimal("0.00"),
        in_stock=True,
        stock_label="In stock",
        product_url="https://partner.example.com/mba",
        image_url=None,
        specs={},
        attributes=attributes or {},
        observed_at=datetime.now(UTC),
        source_attribution="partner-api",
        gtin=gtin,
    )


async def test_cross_store_mapper_matches_compatible_and_rejects_mismatched_variant(
    session: AsyncSession,
) -> None:
    brand = Brand(name="Apple", slug="apple")
    category = Category(name="Laptops", slug="laptops")
    session.add_all([brand, category])
    await session.flush()

    product = Product(
        title="Apple MacBook Air 13-inch M3",
        slug="apple-macbook-air-13-m3",
        brand_id=brand.id,
        category_id=category.id,
    )
    session.add(product)
    await session.flush()

    variant = Variant(
        product_id=product.id,
        sku="APL-MBA13-M3-BLK-256",
        title="Midnight Black 256GB",
        attributes={"color": "black", "storage": "256GB"},
        gtin="036000291452",
    )
    session.add(variant)
    await session.commit()

    mapper = CrossStoreMapper(session)

    # 1. Valid GTIN match
    gtin_res = await mapper.resolve_offer(
        _make_offer(
            title="MacBook Air 13in M3",
            variant_title="Midnight Black 256GB",
            gtin="036000291452",
        )
    )
    assert gtin_res.variant_id == variant.id
    assert gtin_res.match_method == "gtin"

    # 2. Similarity match with matching attributes (no GTIN)
    sim_res = await mapper.resolve_offer(
        _make_offer(
            title="Apple MacBook Air 13-inch M3 [Brand New]",
            variant_title="Midnight Black 256GB",
            attributes={"color": "black", "storage": "256GB"},
        )
    )
    assert sim_res.variant_id == variant.id
    assert sim_res.match_method == "similarity_variant"

    # 3. Conflicting storage variant must NOT match 256GB
    mismatch_res = await mapper.resolve_offer(
        _make_offer(
            title="Apple MacBook Air 13-inch M3",
            variant_title="Midnight Black 512GB",
            attributes={"color": "black", "storage": "512GB"},
        )
    )
    assert mismatch_res.variant_id is None
    assert mismatch_res.match_method == "unmatched"
