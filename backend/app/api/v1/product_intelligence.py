"""Product Intelligence endpoints for value scoring, price trends, and spec matrix."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.product_intelligence import (
    ComparableProduct,
    analyze_price_trend,
    build_comparison_matrix,
    compute_value_score,
    extract_specifications,
    identify_product,
    normalize_product_title,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db_session
from app.models.catalog import Product, Variant
from app.models.retail import ProductMapping
from app.schemas.product_intelligence import (
    ComparableProductOut,
    CompareMatrixOut,
    PriceTrendOut,
    ProductInsightsOut,
    SpecRowOut,
    ValueScoreOut,
)

router = APIRouter(prefix="/product-intelligence", tags=["product-intelligence"])


@router.get("/products/{slug}/insights", response_model=ProductInsightsOut)
async def get_product_insights(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProductInsightsOut:
    """Return canonical title, extracted specs, value score, and historical price trend."""
    stmt = (
        select(Product)
        .where(Product.slug == slug)
        .options(
            selectinload(Product.brand),
            selectinload(Product.reviews),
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
    product = await session.scalar(stmt)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )

    brand_name = product.brand.name if product.brand else None
    canonical_title = normalize_product_title(product.title, brand=brand_name)
    identity = identify_product(title=product.title, brand=brand_name)
    specs = extract_specifications(
        title=product.title,
        description=product.description,
        existing_specs=product.specs,
    )

    history_points: list[PricePoint] = []
    history_prices: list[Decimal] = []
    best_offer: tuple[Decimal, float] | None = None

    for variant in product.variants:
        for mapping in variant.mappings:
            if mapping.current_price is not None and mapping.current_price.in_stock:
                total = mapping.current_price.price + mapping.current_price.shipping_cost
                trust = float(mapping.store.trust_score) if mapping.store else 4.5
                if best_offer is None or total < best_offer[0]:
                    best_offer = (total, trust)
            for hp in mapping.price_history:
                history_points.append(PricePoint(observed_at=hp.observed_at, price=float(hp.price)))
                history_prices.append(hp.price)

    trend = analyze_price_trend(history_points)

    value_score_out: ValueScoreOut | None = None
    if best_offer is not None:
        sorted_hist = sorted(history_prices)
        hist_low = sorted_hist[0] if sorted_hist else best_offer[0]
        hist_med = sorted_hist[len(sorted_hist) // 2] if sorted_hist else best_offer[0]
        avg_rating = (
            sum(r.rating for r in product.reviews) / len(product.reviews)
            if product.reviews
            else 4.5
        )
        vs = compute_value_score(
            current_price=best_offer[0],
            historical_low=hist_low,
            historical_median=hist_med,
            store_trust_score=best_offer[1],
            average_rating=avg_rating,
        )
        value_score_out = ValueScoreOut(
            overall_score=vs.overall_score,
            price_competitiveness=vs.price_competitiveness,
            historical_low_proximity=vs.historical_low_proximity,
            store_trust_component=vs.store_trust_component,
            review_component=vs.review_component,
            tier=vs.tier,
            explanation=vs.explanation,
        )

    return ProductInsightsOut(
        product_slug=product.slug,
        canonical_title=canonical_title,
        model_numbers=list(identity.model_numbers),
        extracted_specs=specs,
        value_score=value_score_out,
        trend=PriceTrendOut(
            direction=trend.direction,
            ma_7d=trend.ma_7d,
            ma_30d=trend.ma_30d,
            ma_90d=trend.ma_90d,
            volatility_percent=trend.volatility_percent,
            slope_per_observation=trend.slope_per_observation,
            support_low=trend.support_low,
            resistance_high=trend.resistance_high,
            summary=trend.summary,
        ),
    )


@router.get("/compare-matrix", response_model=CompareMatrixOut)
async def get_compare_matrix(
    slugs: Annotated[str, Query(description="Comma-separated product slugs")],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> CompareMatrixOut:
    """Build a structured spec-diffing comparison matrix for up to 4 products."""
    slug_list = [s.strip() for s in slugs.split(",") if s.strip()][:4]
    if not slug_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one product slug.",
        )

    stmt = (
        select(Product)
        .where(Product.slug.in_(slug_list))
        .options(
            selectinload(Product.brand),
            selectinload(Product.variants)
            .selectinload(Variant.mappings)
            .selectinload(ProductMapping.current_price),
        )
    )
    rows = (await session.scalars(stmt)).all()
    comparables: list[ComparableProduct] = []
    for product in rows:
        prices = [
            m.current_price.price + m.current_price.shipping_cost
            for v in product.variants
            for m in v.mappings
            if m.current_price is not None
        ]
        if not prices:
            continue
        specs = extract_specifications(
            title=product.title,
            description=product.description,
            existing_specs=product.specs,
        )
        comparables.append(
            ComparableProduct(
                slug=product.slug,
                title=product.title,
                brand=product.brand.name if product.brand else "Unknown",
                price=min(prices),
                specs=specs,
            )
        )

    matrix = build_comparison_matrix(comparables)
    return CompareMatrixOut(
        products=[
            ComparableProductOut(
                slug=p.slug,
                title=p.title,
                brand=p.brand,
                price=p.price,
                specs=p.specs,
            )
            for p in matrix.products
        ],
        cheapest_slug=matrix.cheapest_slug,
        spec_rows=[
            SpecRowOut(
                spec_key=r.spec_key,
                values_by_slug=r.values_by_slug,
                differs=r.differs,
                winner_slug=r.winner_slug,
            )
            for r in matrix.spec_rows
        ],
        summary=matrix.summary,
    )
