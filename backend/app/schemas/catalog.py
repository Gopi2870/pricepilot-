"""Pydantic schemas for product discovery, comparison, and price history."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None = None


class StoreOfferOut(BaseModel):
    mapping_id: uuid.UUID
    store_name: str
    store_slug: str
    seller_name: str
    seller_is_official: bool
    currency: str
    price: Decimal
    original_price: Decimal | None = None
    shipping_cost: Decimal
    total_price: Decimal
    discount_percent: float | None = None
    in_stock: bool
    stock_label: str | None = None
    product_url: str
    observed_at: datetime
    is_simulated: bool


class PriceHistoryPointOut(BaseModel):
    observed_at: datetime
    price: Decimal
    shipping_cost: Decimal
    store_name: str


class VariantOut(BaseModel):
    id: uuid.UUID
    sku: str
    title: str
    attributes: dict[str, object]
    msrp: Decimal | None = None
    offers: list[StoreOfferOut]


class ProductSummaryOut(BaseModel):
    id: uuid.UUID
    title: str
    slug: str
    brand_name: str | None = None
    category_name: str | None = None
    lowest_price: Decimal | None = None
    highest_original_price: Decimal | None = None
    discount_percent: float | None = None
    store_count: int = 0
    in_stock: bool = False
    is_simulated: bool = False


class ProductDetailOut(BaseModel):
    id: uuid.UUID
    title: str
    slug: str
    description: str | None = None
    image_url: str | None = None
    specs: dict[str, object]
    brand: BrandOut | None = None
    category: CategoryOut | None = None
    lowest_current_price: Decimal | None = None
    historical_lowest_price: Decimal | None = None
    historical_average_price: Decimal | None = None
    is_simulated: bool
    variants: list[VariantOut]
    price_history: list[PriceHistoryPointOut]
    similar_products: list[ProductSummaryOut]


class ProductSearchResponse(BaseModel):
    items: list[ProductSummaryOut]
    total: int
    page: int
    page_size: int
    brands: list[BrandOut]
    categories: list[CategoryOut]


class ProductCompareResponse(BaseModel):
    products: list[ProductDetailOut]
