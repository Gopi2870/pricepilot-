"""AI price forecasting and genuine discount intelligence endpoints."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pricepilot_ai import PricePoint, analyze_discount, forecast_price
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db_session
from app.models.catalog import Product, Variant
from app.models.intelligence import AIModelVersion, PricePrediction
from app.models.retail import ProductMapping
from app.schemas.intelligence import (
    DiscountAssessmentOut,
    PriceForecastOut,
    RankedDealOut,
)

router = APIRouter(prefix="/intelligence", tags=["intelligence"])


async def _ensure_active_model_version(
    session: AsyncSession, algorithm: str
) -> AIModelVersion:
    model = await session.scalar(
        select(AIModelVersion).where(
            AIModelVersion.model_name == "price_forecaster",
            AIModelVersion.algorithm == algorithm,
            AIModelVersion.is_active.is_(True),
        )
    )
    if model is None:
        model = AIModelVersion(
            model_name="price_forecaster",
            version="1.0.0",
            algorithm=algorithm,
            metrics={"ensemble": "RandomForest+GradientBoosting"},
            is_active=True,
            trained_at=datetime.now(UTC),
        )
        session.add(model)
        await session.flush()
    return model


@router.get("/products/{slug}/forecast", response_model=PriceForecastOut)
async def get_product_forecast(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    horizon_days: Annotated[int, Query(ge=3, le=60)] = 14,
) -> PriceForecastOut:
    """Compute and persist a short-term price forecast and discount check for a product."""
    stmt = (
        select(Product)
        .where(Product.slug == slug)
        .options(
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

    history_points: list[PricePoint] = []
    history_decimals: list[Decimal] = []
    current_prices: list[Decimal] = []
    original_prices: list[Decimal] = []

    for variant in product.variants:
        for mapping in variant.mappings:
            if mapping.current_price is not None and mapping.current_price.in_stock:
                current_prices.append(
                    mapping.current_price.price + mapping.current_price.shipping_cost
                )
                if mapping.current_price.original_price is not None:
                    original_prices.append(mapping.current_price.original_price)
            for hp in mapping.price_history:
                history_points.append(PricePoint(observed_at=hp.observed_at, price=float(hp.price)))
                history_decimals.append(hp.price)

    current_best = min(current_prices) if current_prices else None
    highest_orig = max(original_prices) if original_prices else None

    forecast = forecast_price(history_points, horizon_days=horizon_days)
    model_version = await _ensure_active_model_version(session, forecast.algorithm)
    session.add(
        PricePrediction(
            product_id=product.id,
            model_version_id=model_version.id,
            horizon_days=forecast.horizon_days,
            predicted_price=forecast.predicted_price,
            lower_bound=forecast.lower_bound,
            upper_bound=forecast.upper_bound,
            confidence_score=Decimal(str(forecast.confidence_score)),
            recommendation_action=forecast.recommendation_action,
            explanation=forecast.explanation,
            predicted_for_date=forecast.predicted_for_date,
        )
    )
    await session.flush()

    assessment = analyze_discount(
        current_price=current_best if current_best is not None else forecast.predicted_price,
        original_price=highest_orig,
        historical_prices=history_decimals,
    )

    return PriceForecastOut(
        product_id=product.id,
        product_slug=product.slug,
        product_title=product.title,
        current_best_price=current_best,
        horizon_days=forecast.horizon_days,
        predicted_price=forecast.predicted_price,
        lower_bound=forecast.lower_bound,
        upper_bound=forecast.upper_bound,
        confidence_score=forecast.confidence_score,
        recommendation_action=forecast.recommendation_action,
        explanation=forecast.explanation,
        algorithm=forecast.algorithm,
        predicted_for_date=forecast.predicted_for_date,
        discount_assessment=DiscountAssessmentOut(
            genuine_score=assessment.genuine_score,
            is_genuine_deal=assessment.is_genuine_deal,
            suspicious_list_inflation=assessment.suspicious_list_inflation,
            savings_vs_median=assessment.savings_vs_median,
            verdict=assessment.verdict,
        ),
    )


@router.get("/deals", response_model=list[RankedDealOut])
async def list_verified_deals(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[RankedDealOut]:
    """Rank catalog products by their genuine discount score."""
    stmt = (
        select(Product)
        .where(Product.is_active.is_(True))
        .options(
            selectinload(Product.brand),
            selectinload(Product.category),
            selectinload(Product.variants)
            .selectinload(Variant.mappings)
            .selectinload(ProductMapping.current_price),
            selectinload(Product.variants)
            .selectinload(Variant.mappings)
            .selectinload(ProductMapping.price_history),
        )
    )
    products = (await session.scalars(stmt)).all()
    ranked: list[RankedDealOut] = []

    for product in products:
        current_prices: list[Decimal] = []
        original_prices: list[Decimal] = []
        history_decimals: list[Decimal] = []

        for variant in product.variants:
            for mapping in variant.mappings:
                if mapping.current_price is not None and mapping.current_price.in_stock:
                    current_prices.append(
                        mapping.current_price.price + mapping.current_price.shipping_cost
                    )
                    if mapping.current_price.original_price is not None:
                        original_prices.append(mapping.current_price.original_price)
                for hp in mapping.price_history:
                    history_decimals.append(hp.price)

        if not current_prices:
            continue

        best = min(current_prices)
        orig = max(original_prices) if original_prices else None
        assessment = analyze_discount(
            current_price=best,
            original_price=orig,
            historical_prices=history_decimals,
        )
        ranked.append(
            RankedDealOut(
                product_id=product.id,
                product_slug=product.slug,
                product_title=product.title,
                brand_name=product.brand.name if product.brand else None,
                category_name=product.category.name if product.category else None,
                current_best_price=best,
                original_price=orig,
                genuine_score=assessment.genuine_score,
                is_genuine_deal=assessment.is_genuine_deal,
                suspicious_list_inflation=assessment.suspicious_list_inflation,
                savings_vs_median=assessment.savings_vs_median,
                verdict=assessment.verdict,
                is_simulated=product.is_simulated,
            )
        )

    ranked.sort(key=lambda d: d.genuine_score, reverse=True)
    return ranked
