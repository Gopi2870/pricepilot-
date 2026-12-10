"""Tests for Phase 19 PR #68: click throttling and conversion attribution."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.models.catalog import Brand, Category, Product, Variant
from app.models.retail import ProductMapping, Store
from app.services.monetization.attribution import (
    AffiliateAttributionService,
    evaluate_conversion_window,
)


def test_evaluate_conversion_window_accepts_within_30d_and_rejects_expired() -> None:
    clicked = datetime(2026, 1, 1, tzinfo=UTC)
    ok = evaluate_conversion_window(clicked, clicked + timedelta(days=5), window_days=30)
    assert ok.eligible is True

    expired = evaluate_conversion_window(clicked, clicked + timedelta(days=45), window_days=30)
    assert expired.eligible is False


async def test_attribution_service_reconciles_valid_and_expired_conversions() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        brand = Brand(name="Sony", slug="sony")
        cat = Category(name="Audio", slug="audio")
        store = Store(
            name="DemoStore", slug="demostore", domain="demo.example.com", provider_key="demo"
        )
        session.add_all([brand, cat, store])
        await session.flush()

        product = Product(
            title="Sony XM5", slug="sony-xm5", brand_id=brand.id, category_id=cat.id
        )
        session.add(product)
        await session.flush()

        variant = Variant(product_id=product.id, sku="XM5-BLK", title="Black")
        session.add(variant)
        await session.flush()

        mapping = ProductMapping(
            variant_id=variant.id,
            store_id=store.id,
            external_product_id="XM5-1",
            product_url="https://demo.example.com/xm5",
        )
        session.add(mapping)
        await session.flush()

        svc = AffiliateAttributionService(session)
        click, throttled = await svc.record_click_with_throttle(
            mapping.id, user_id=None, tracking_code="pp_attr_1"
        )
        assert throttled is False

        conv_ok, dec_ok = await svc.reconcile_conversion(
            "pp_attr_1",
            order_value=Decimal("300.00"),
            commission_amount=Decimal("12.00"),
            converted_at=click.created_at + timedelta(days=2),
        )
        assert dec_ok.eligible is True
        assert conv_ok.status == "confirmed"
        assert conv_ok.commission_amount == Decimal("12.00")

        conv_late, dec_late = await svc.reconcile_conversion(
            "pp_attr_1",
            order_value=Decimal("300.00"),
            commission_amount=Decimal("12.00"),
            window_days=30,
            converted_at=click.created_at + timedelta(days=40),
        )
        assert dec_late.eligible is False
        assert conv_late.status == "out_of_window"
        assert conv_late.commission_amount == Decimal("0.00")

    await engine.dispose()
