"""Product discovery, search, multi-store comparison, and catalog sync endpoints."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pricepilot_data.providers.simulated import SimulatedCatalogProvider
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db_session
from app.integrations.catalog_sync import sync_provider_offers
from app.repositories.catalog_repository import CatalogRepository
from app.schemas.catalog import (
    BrandOut,
    CategoryOut,
    ProductCompareResponse,
    ProductDetailOut,
    ProductSearchResponse,
)

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/products", response_model=ProductSearchResponse)
async def search_products(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    q: str | None = None,
    category: str | None = None,
    brand: str | None = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    in_stock_only: bool = False,
    sort_by: Annotated[
        str, Query(pattern="^(relevance|price_asc|price_desc|discount)$")
    ] = "relevance",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ProductSearchResponse:
    """Search and filter products with store offer counts and best prices."""
    repo = CatalogRepository(session)
    return await repo.search_products(
        query=q,
        category_slug=category,
        brand_slug=brand,
        min_price=min_price,
        max_price=max_price,
        in_stock_only=in_stock_only,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )


@router.get("/products/{slug}", response_model=ProductDetailOut)
async def get_product_detail(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProductDetailOut:
    """Fetch full product details, multi-store offers, price history, and similar items."""
    repo = CatalogRepository(session)
    detail = await repo.get_product_detail(slug)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="We couldn't find that product in our catalog.",
        )
    return detail


@router.get("/compare", response_model=ProductCompareResponse)
async def compare_products(
    slugs: Annotated[str, Query(description="Comma-separated product slugs to compare")],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProductCompareResponse:
    """Compare up to four products side by side."""
    slug_list = [s.strip() for s in slugs.split(",") if s.strip()][:4]
    if not slug_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Select at least one product to compare.",
        )
    repo = CatalogRepository(session)
    products: list[ProductDetailOut] = []
    for slug in slug_list:
        detail = await repo.get_product_detail(slug)
        if detail is not None:
            products.append(detail)
    return ProductCompareResponse(products=products)


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CategoryOut]:
    """List available product categories."""
    return await CatalogRepository(session).list_categories()


@router.get("/brands", response_model=list[BrandOut])
async def list_brands(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[BrandOut]:
    """List available product brands."""
    return await CatalogRepository(session).list_brands()


@router.post("/sync-simulated")
async def sync_simulated_catalog(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> dict[str, object]:
    """Populate the database with clearly labeled simulated development products."""
    settings = get_settings()
    if not settings.simulated_data_mode:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Simulated data mode is disabled in this environment.",
        )
    summary = await sync_provider_offers(session, SimulatedCatalogProvider())
    return {
        "message": "Simulated development catalog synced.",
        "fetched": summary.fetched,
        "upserted_mappings": summary.upserted_mappings,
        "history_points_added": summary.history_points_added,
    }
