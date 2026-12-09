"""Integration tests for ORM models, relationships, and database constraints."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.models import (
    Brand,
    Category,
    PriceAlert,
    PriceHistory,
    Product,
    ProductMapping,
    ProductPrice,
    Review,
    Role,
    Store,
    User,
    Variant,
    Wishlist,
    WishlistItem,
)


@pytest.fixture
async def db_session() -> AsyncSession:
    """Provide a clean in-memory SQLite async session per test."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session

    await engine.dispose()


async def test_all_expected_tables_registered() -> None:
    expected_tables = {
        "roles",
        "users",
        "refresh_tokens",
        "email_verification_tokens",
        "password_reset_tokens",
        "brands",
        "categories",
        "products",
        "variants",
        "reviews",
        "stores",
        "sellers",
        "product_mappings",
        "product_prices",
        "price_history",
        "coupons",
        "price_alerts",
        "wishlists",
        "wishlist_items",
        "notifications",
        "ai_model_versions",
        "price_predictions",
        "recommendations",
        "subscriptions",
        "payments",
        "affiliate_clicks",
        "affiliate_conversions",
        "audit_logs",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))


async def test_catalog_pricing_and_tracking_relationships(db_session: AsyncSession) -> None:
    role = Role(name="shopper", description="Standard shopper")
    db_session.add(role)
    await db_session.flush()

    user = User(
        email="alex@example.com",
        full_name="Alex Rivera",
        role_id=role.id,
        is_email_verified=True,
    )
    brand = Brand(name="Sony", slug="sony")
    category = Category(name="Headphones", slug="headphones")
    store = Store(name="BestBuy", slug="bestbuy", domain="bestbuy.com", provider_key="bestbuy")
    db_session.add_all([user, brand, category, store])
    await db_session.flush()

    product = Product(
        title="Sony WH-1000XM5 Wireless Headphones",
        slug="sony-wh-1000xm5",
        brand_id=brand.id,
        category_id=category.id,
        specs={"anc": True, "battery_hours": 30},
    )
    db_session.add(product)
    await db_session.flush()

    variant = Variant(
        product_id=product.id,
        sku="SONY-XM5-BLK",
        title="Midnight Black",
        attributes={"color": "Black"},
        msrp=Decimal("399.99"),
    )
    db_session.add(variant)
    await db_session.flush()

    mapping = ProductMapping(
        variant_id=variant.id,
        store_id=store.id,
        external_product_id="BBY-6505727",
        product_url="https://bestbuy.com/example/xm5",
    )
    db_session.add(mapping)
    await db_session.flush()

    now = datetime.now(UTC)
    current_price = ProductPrice(
        mapping_id=mapping.id,
        price=Decimal("329.99"),
        original_price=Decimal("399.99"),
        shipping_cost=Decimal("0.00"),
        in_stock=True,
        observed_at=now,
    )
    history_point = PriceHistory(
        mapping_id=mapping.id,
        price=Decimal("349.99"),
        shipping_cost=Decimal("0.00"),
        in_stock=True,
        observed_at=now,
        source_attribution="bestbuy-api",
    )
    alert = PriceAlert(
        user_id=user.id,
        variant_id=variant.id,
        target_price=Decimal("299.00"),
    )
    wishlist = Wishlist(user_id=user.id, name="Audio Gear")
    db_session.add_all([current_price, history_point, alert, wishlist])
    await db_session.flush()

    wishlist_item = WishlistItem(wishlist_id=wishlist.id, variant_id=variant.id)
    db_session.add(wishlist_item)
    await db_session.commit()

    fetched = await db_session.scalar(select(Product).where(Product.slug == "sony-wh-1000xm5"))
    assert fetched is not None
    assert fetched.title == "Sony WH-1000XM5 Wireless Headphones"


async def test_review_rating_check_constraint(db_session: AsyncSession) -> None:
    product = Product(title="Test Gadget", slug="test-gadget")
    db_session.add(product)
    await db_session.flush()

    invalid_review = Review(product_id=product.id, rating=6, title="Invalid")
    db_session.add(invalid_review)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()
