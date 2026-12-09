"""Catalog synchronization service persisting normalized provider offers."""

from __future__ import annotations

from dataclasses import dataclass

from pricepilot_data.normalization import normalize_offer, slugify
from pricepilot_data.providers.base import NormalizedOffer, RetailProvider, with_retries
from pricepilot_data.validation import validate_offers
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalog import Brand, Category, Product, Variant
from app.models.retail import PriceHistory, ProductMapping, ProductPrice, Seller, Store


@dataclass(slots=True)
class SyncSummary:
    """Counts produced by a provider sync run."""

    fetched: int
    valid: int
    rejected: int
    upserted_mappings: int
    history_points_added: int


async def _get_or_create_brand(session: AsyncSession, name: str) -> Brand:
    slug = slugify(name)
    brand = await session.scalar(select(Brand).where(Brand.slug == slug))
    if brand is None:
        brand = Brand(name=name, slug=slug)
        session.add(brand)
        await session.flush()
    return brand


async def _get_or_create_category(session: AsyncSession, name: str) -> Category:
    slug = slugify(name)
    category = await session.scalar(select(Category).where(Category.slug == slug))
    if category is None:
        category = Category(name=name, slug=slug)
        session.add(category)
        await session.flush()
    return category


async def _get_or_create_store(session: AsyncSession, offer: NormalizedOffer) -> Store:
    store = await session.scalar(select(Store).where(Store.slug == offer.store_slug))
    if store is None:
        store = Store(
            name=offer.store_name,
            slug=offer.store_slug,
            domain=offer.store_domain,
            provider_key=offer.provider_key,
        )
        session.add(store)
        await session.flush()
    return store


async def _get_or_create_seller(
    session: AsyncSession, store: Store, offer: NormalizedOffer
) -> Seller:
    seller = await session.scalar(
        select(Seller).where(
            Seller.store_id == store.id,
            Seller.external_seller_id == offer.seller_external_id,
        )
    )
    if seller is None:
        seller = Seller(
            store_id=store.id,
            external_seller_id=offer.seller_external_id,
            name=offer.seller_name,
            is_official=offer.seller_is_official,
        )
        session.add(seller)
        await session.flush()
    return seller


async def sync_provider_offers(
    session: AsyncSession,
    provider: RetailProvider,
    *,
    query: str | None = None,
) -> SyncSummary:
    """Fetch, normalize, validate, and upsert offers from a retail provider."""
    raw_offers = await with_retries(
        lambda: provider.fetch_offers(query=query),
        max_retries=provider.config.max_retries,
    )
    normalized = [normalize_offer(item) for item in raw_offers]
    validation = validate_offers(normalized)

    upserted = 0
    history_added = 0

    for offer in validation.valid:
        brand = await _get_or_create_brand(session, offer.brand_name)
        category = await _get_or_create_category(session, offer.category_name)
        store = await _get_or_create_store(session, offer)
        seller = await _get_or_create_seller(session, store, offer)

        product = await session.scalar(select(Product).where(Product.slug == offer.product_slug))
        if product is None:
            product = Product(
                title=offer.product_title,
                slug=offer.product_slug,
                brand_id=brand.id,
                category_id=category.id,
                image_url=offer.image_url,
                specs=offer.specs,
                is_simulated=offer.is_simulated,
            )
            session.add(product)
            await session.flush()

        variant = await session.scalar(select(Variant).where(Variant.sku == offer.variant_sku))
        if variant is None:
            variant = Variant(
                product_id=product.id,
                sku=offer.variant_sku,
                title=offer.variant_title,
                attributes=offer.attributes,
                gtin=offer.gtin,
                msrp=offer.msrp,
            )
            session.add(variant)
            await session.flush()

        mapping = await session.scalar(
            select(ProductMapping).where(
                ProductMapping.store_id == store.id,
                ProductMapping.external_product_id == offer.external_product_id,
            )
        )
        if mapping is None:
            mapping = ProductMapping(
                variant_id=variant.id,
                store_id=store.id,
                seller_id=seller.id,
                external_product_id=offer.external_product_id,
                product_url=offer.product_url,
                last_synced_at=offer.observed_at,
                is_simulated=offer.is_simulated,
            )
            session.add(mapping)
            await session.flush()
        else:
            mapping.last_synced_at = offer.observed_at

        current_price = await session.scalar(
            select(ProductPrice).where(ProductPrice.mapping_id == mapping.id)
        )
        if current_price is None:
            current_price = ProductPrice(
                mapping_id=mapping.id,
                currency=offer.currency,
                price=offer.price,
                original_price=offer.original_price,
                shipping_cost=offer.shipping_cost,
                in_stock=offer.in_stock,
                stock_label=offer.stock_label,
                observed_at=offer.observed_at,
                is_simulated=offer.is_simulated,
            )
            session.add(current_price)
        else:
            current_price.price = offer.price
            current_price.original_price = offer.original_price
            current_price.shipping_cost = offer.shipping_cost
            current_price.in_stock = offer.in_stock
            current_price.stock_label = offer.stock_label
            current_price.observed_at = offer.observed_at

        existing_history = await session.scalar(
            select(PriceHistory.id).where(PriceHistory.mapping_id == mapping.id).limit(1)
        )
        if existing_history is None:
            for hist_date, hist_price in offer.historical_prices:
                session.add(
                    PriceHistory(
                        mapping_id=mapping.id,
                        currency=offer.currency,
                        price=hist_price,
                        shipping_cost=offer.shipping_cost,
                        in_stock=True,
                        observed_at=hist_date,
                        source_attribution=offer.source_attribution,
                        is_simulated=offer.is_simulated,
                    )
                )
                history_added += 1

        session.add(
            PriceHistory(
                mapping_id=mapping.id,
                currency=offer.currency,
                price=offer.price,
                shipping_cost=offer.shipping_cost,
                in_stock=offer.in_stock,
                observed_at=offer.observed_at,
                source_attribution=offer.source_attribution,
                is_simulated=offer.is_simulated,
            )
        )
        history_added += 1
        upserted += 1

    await session.flush()
    return SyncSummary(
        fetched=len(raw_offers),
        valid=len(validation.valid),
        rejected=len(validation.rejected_reasons),
        upserted_mappings=upserted,
        history_points_added=history_added,
    )
