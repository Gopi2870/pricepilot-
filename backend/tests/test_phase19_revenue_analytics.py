"""Tests for Phase 19 PR #69: SaaS and affiliate revenue analytics."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.security import hash_password
from app.db.base import Base
from app.models.catalog import Brand, Category, Product, Variant
from app.models.commerce import (
    AffiliateClick,
    AffiliateConversion,
    Payment,
    Subscription,
)
from app.models.retail import ProductMapping, Store
from app.models.user import User
from app.repositories.user_repository import RoleRepository
from app.services.monetization.revenue_analytics import RevenueAnalyticsService


async def test_revenue_analytics_computes_mrr_arr_churn_and_epc() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        roles = await RoleRepository(session).ensure_default_roles()
        u1 = User(
            email="pro1@pricepilot.io",
            full_name="Pro One",
            password_hash=hash_password("StrongPass123!"),
            role_id=roles["shopper"].id,
        )
        u2 = User(
            email="churned@pricepilot.io",
            full_name="Churned User",
            password_hash=hash_password("StrongPass123!"),
            role_id=roles["shopper"].id,
        )
        brand = Brand(name="Sony", slug="sony")
        cat = Category(name="Audio", slug="audio")
        store = Store(
            name="DemoStore", slug="demostore", domain="demo.example.com", provider_key="demo"
        )
        session.add_all([u1, u2, brand, cat, store])
        await session.flush()

        s1 = Subscription(user_id=u1.id, plan_tier="pro", status="active")
        s2 = Subscription(user_id=u2.id, plan_tier="pro", status="canceled")
        session.add_all([s1, s2])
        await session.flush()

        session.add(
            Payment(
                subscription_id=s1.id,
                amount=Decimal("9.99"),
                currency="USD",
                status="succeeded",
                paid_at=datetime.now(UTC),
            )
        )

        product = Product(
            title="Sony XM5", slug="sony-xm5", brand_id=brand.id, category_id=cat.id
        )
        session.add(product)
        await session.flush()
        variant = Variant(product_id=product.id, sku="XM5", title="Black")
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

        c1 = AffiliateClick(mapping_id=mapping.id, tracking_code="c1")
        c2 = AffiliateClick(mapping_id=mapping.id, tracking_code="c2")
        session.add_all([c1, c2])
        await session.flush()

        session.add(
            AffiliateConversion(
                click_id=c1.id,
                order_value=Decimal("200.00"),
                commission_amount=Decimal("10.00"),
                status="confirmed",
                converted_at=datetime.now(UTC),
            )
        )
        await session.flush()

        report = await RevenueAnalyticsService(session).build_combined_report()
        assert report.saas.active_paid_subscriptions == 1
        assert report.saas.canceled_subscriptions == 1
        assert report.saas.mrr == Decimal("9.99")
        assert report.saas.arr == Decimal("119.88")
        assert report.saas.churn_rate_pct == 50.0
        assert report.affiliate.total_clicks == 2
        assert report.affiliate.epc == Decimal("5.00")
        assert report.total_monthly_run_rate == Decimal("19.99")

    await engine.dispose()
