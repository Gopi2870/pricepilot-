"""Repository queries for product discovery, multi-store comparison, and history."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalog import Brand, Category, Product, Variant
from app.models.retail import PriceHistory, ProductMapping
from app.schemas.catalog import (
    BrandOut,
    CategoryOut,
    PriceHistoryPointOut,
    ProductDetailOut,
    ProductSearchResponse,
    ProductSummaryOut,
    StoreOfferOut,
    VariantOut,
)


def _compute_discount(price: Decimal, original: Decimal | None) -> float | None:
    if original is None or original <= price or original <= Decimal("0"):
        return None
    pct = ((original - price) / original) * Decimal("100")
    return round(float(pct), 1)


def _summarize_product(product: Product) -> ProductSummaryOut:
    prices: list[Decimal] = []
    originals: list[Decimal] = []
    store_ids: set[str] = set()
    any_in_stock = False

    for variant in product.variants:
        for mapping in variant.mappings:
            store_ids.add(str(mapping.store_id))
            if mapping.current_price is not None:
                total = mapping.current_price.price + mapping.current_price.shipping_cost
                prices.append(total)
                if mapping.current_price.original_price is not None:
                    originals.append(mapping.current_price.original_price)
                if mapping.current_price.in_stock:
                    any_in_stock = True

    lowest = min(prices) if prices else None
    highest_orig = max(originals) if originals else None
    discount = _compute_discount(lowest, highest_orig) if lowest is not None else None

    return ProductSummaryOut(
        id=product.id,
        title=product.title,
        slug=product.slug,
        brand_name=product.brand.name if product.brand else None,
        category_name=product.category.name if product.category else None,
        lowest_price=lowest,
        highest_original_price=highest_orig,
        discount_percent=discount,
        store_count=len(store_ids),
        in_stock=any_in_stock,
        is_simulated=product.is_simulated,
    )


class CatalogRepository:
    """Queries for searching, filtering, and comparing products."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_brands(self) -> list[BrandOut]:
        rows = (await self.session.scalars(select(Brand).order_by(Brand.name))).all()
        return [BrandOut.model_validate(b) for b in rows]

    async def list_categories(self) -> list[CategoryOut]:
        rows = (await self.session.scalars(select(Category).order_by(Category.name))).all()
        return [CategoryOut.model_validate(c) for c in rows]

    async def search_products(
        self,
        *,
        query: str | None = None,
        category_slug: str | None = None,
        brand_slug: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        in_stock_only: bool = False,
        sort_by: str = "relevance",
        page: int = 1,
        page_size: int = 20,
    ) -> ProductSearchResponse:
        stmt = (
            select(Product)
            .where(Product.is_active.is_(True))
            .options(
                selectinload(Product.brand),
                selectinload(Product.category),
                selectinload(Product.variants)
                .selectinload(Variant.mappings)
                .selectinload(ProductMapping.current_price),
            )
        )
        if query:
            stmt = stmt.where(Product.title.ilike(f"%{query.strip()}%"))
        if category_slug:
            stmt = stmt.join(Product.category).where(Category.slug == category_slug)
        if brand_slug:
            stmt = stmt.join(Product.brand).where(Brand.slug == brand_slug)

        all_products = (await self.session.scalars(stmt)).all()
        summaries = [_summarize_product(p) for p in all_products]

        if min_price is not None:
            summaries = [
                s for s in summaries if s.lowest_price is not None and s.lowest_price >= min_price
            ]
        if max_price is not None:
            summaries = [
                s for s in summaries if s.lowest_price is not None and s.lowest_price <= max_price
            ]
        if in_stock_only:
            summaries = [s for s in summaries if s.in_stock]

        if sort_by == "price_asc":
            summaries.sort(
                key=lambda s: s.lowest_price if s.lowest_price is not None else Decimal("999999")
            )
        elif sort_by == "price_desc":
            summaries.sort(
                key=lambda s: s.lowest_price if s.lowest_price is not None else Decimal("0"),
                reverse=True,
            )
        elif sort_by == "discount":
            summaries.sort(key=lambda s: s.discount_percent or 0.0, reverse=True)

        total = len(summaries)
        start = (page - 1) * page_size
        paged = summaries[start : start + page_size]

        return ProductSearchResponse(
            items=paged,
            total=total,
            page=page,
            page_size=page_size,
            brands=await self.list_brands(),
            categories=await self.list_categories(),
        )

    async def get_product_detail(self, slug: str) -> ProductDetailOut | None:
        stmt = (
            select(Product)
            .where(Product.slug == slug)
            .options(
                selectinload(Product.brand),
                selectinload(Product.category),
                selectinload(Product.variants)
                .selectinload(Variant.mappings)
                .selectinload(ProductMapping.store),
                selectinload(Product.variants)
                .selectinload(Variant.mappings)
                .selectinload(ProductMapping.current_price),
                selectinload(Product.variants)
                .selectinload(Variant.mappings)
                .selectinload(ProductMapping.price_history),
            )
        )
        product = await self.session.scalar(stmt)
        if product is None:
            return None

        variants_out: list[VariantOut] = []
        all_current_totals: list[Decimal] = []
        history_points: list[PriceHistoryPointOut] = []
        history_prices: list[Decimal] = []

        for variant in product.variants:
            offers: list[StoreOfferOut] = []
            for mapping in variant.mappings:
                cp = mapping.current_price
                if cp is not None:
                    total = cp.price + cp.shipping_cost
                    all_current_totals.append(total)
                    offers.append(
                        StoreOfferOut(
                            mapping_id=mapping.id,
                            store_name=mapping.store.name,
                            store_slug=mapping.store.slug,
                            seller_name=mapping.store.name,
                            seller_is_official=True,
                            currency=cp.currency,
                            price=cp.price,
                            original_price=cp.original_price,
                            shipping_cost=cp.shipping_cost,
                            total_price=total,
                            discount_percent=_compute_discount(cp.price, cp.original_price),
                            in_stock=cp.in_stock,
                            stock_label=cp.stock_label,
                            product_url=mapping.product_url,
                            observed_at=cp.observed_at,
                            is_simulated=mapping.is_simulated,
                        )
                    )
                for hp in mapping.price_history:
                    history_prices.append(hp.price)
                    history_points.append(
                        PriceHistoryPointOut(
                            observed_at=hp.observed_at,
                            price=hp.price,
                            shipping_cost=hp.shipping_cost,
                            store_name=mapping.store.name,
                        )
                    )

            offers.sort(key=lambda o: o.total_price)
            variants_out.append(
                VariantOut(
                    id=variant.id,
                    sku=variant.sku,
                    title=variant.title,
                    attributes=variant.attributes,
                    msrp=variant.msrp,
                    offers=offers,
                )
            )

        history_points.sort(key=lambda h: h.observed_at)
        hist_low = min(history_prices) if history_prices else None
        hist_avg = (
            (sum(history_prices) / Decimal(len(history_prices))).quantize(Decimal("0.01"))
            if history_prices
            else None
        )

        similar_stmt = (
            select(Product)
            .where(Product.id != product.id, Product.is_active.is_(True))
            .options(
                selectinload(Product.brand),
                selectinload(Product.category),
                selectinload(Product.variants)
                .selectinload(Variant.mappings)
                .selectinload(ProductMapping.current_price),
            )
            .limit(4)
        )
        if product.category_id is not None:
            similar_stmt = similar_stmt.where(Product.category_id == product.category_id)
        similar_rows = (await self.session.scalars(similar_stmt)).all()

        return ProductDetailOut(
            id=product.id,
            title=product.title,
            slug=product.slug,
            description=product.description,
            image_url=product.image_url,
            specs=product.specs,
            brand=BrandOut.model_validate(product.brand) if product.brand else None,
            category=CategoryOut.model_validate(product.category) if product.category else None,
            lowest_current_price=min(all_current_totals) if all_current_totals else None,
            historical_lowest_price=hist_low,
            historical_average_price=hist_avg,
            is_simulated=product.is_simulated,
            variants=variants_out,
            price_history=history_points,
            similar_products=[_summarize_product(p) for p in similar_rows],
        )


__all__ = ["CatalogRepository", "PriceHistory"]
