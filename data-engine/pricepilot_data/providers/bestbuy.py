"""Authorized BestBuy Products API provider adapter."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import httpx

from pricepilot_data.providers.base import (
    NormalizedOffer,
    ProviderAuthConfig,
    ProviderError,
    RetailProvider,
)


class BestBuyProvider(RetailProvider):
    """Fetches product offers from the official BestBuy Products API."""

    BASE_URL = "https://api.bestbuy.com/v1/products"

    def __init__(
        self,
        api_key: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(
            ProviderAuthConfig(
                provider_key="bestbuy_api",
                display_name="BestBuy Products API",
                api_key=api_key,
                requests_per_second=4.0,
                max_retries=2,
                freshness_ttl_minutes=60,
            )
        )
        self._transport = transport

    def parse_payload(self, payload: dict[str, Any]) -> list[NormalizedOffer]:
        """Parse a BestBuy API JSON payload into NormalizedOffer records."""
        now = datetime.now(UTC)
        offers: list[NormalizedOffer] = []
        for item in payload.get("products", []):
            sku = str(item.get("sku", "")).strip()
            name = str(item.get("name", "")).strip()
            if not sku or not name:
                continue

            sale_price = Decimal(str(item.get("salePrice", item.get("regularPrice", "0"))))
            regular_price_raw = item.get("regularPrice")
            regular_price = (
                Decimal(str(regular_price_raw)) if regular_price_raw is not None else None
            )
            shipping_raw = item.get("shippingCost", "0")
            shipping = Decimal(str(shipping_raw)) if shipping_raw is not None else Decimal("0.00")

            offers.append(
                NormalizedOffer(
                    external_product_id=f"BBY-{sku}",
                    store_name="BestBuy",
                    store_slug="bestbuy",
                    store_domain="bestbuy.com",
                    provider_key=self.config.provider_key,
                    seller_name="BestBuy Official",
                    seller_external_id="bestbuy-official",
                    seller_is_official=True,
                    product_title=name,
                    product_slug="",
                    brand_name=str(item.get("manufacturer") or "Unknown"),
                    category_name=str(
                        (item.get("categoryPath") or [{}])[-1].get("name", "Electronics")
                    ),
                    variant_sku=f"BBY-{sku}",
                    variant_title=name,
                    currency="USD",
                    price=sale_price,
                    original_price=regular_price,
                    shipping_cost=shipping,
                    in_stock=bool(item.get("onlineAvailability", True)),
                    stock_label=(
                        "In stock" if item.get("onlineAvailability", True) else "Out of stock"
                    ),
                    product_url=str(item.get("url") or f"https://www.bestbuy.com/site/{sku}.p"),
                    image_url=item.get("image"),
                    specs={"model": item.get("modelNumber", "")},
                    attributes={},
                    observed_at=now,
                    source_attribution="bestbuy-products-api",
                    is_simulated=False,
                    gtin=str(item.get("upc")) if item.get("upc") else None,
                    msrp=regular_price,
                )
            )
        return offers

    async def fetch_offers(self, query: str | None = None) -> list[NormalizedOffer]:
        if not self.config.is_configured:
            raise ProviderError("BestBuy API key is not configured.")

        await self.rate_limiter.acquire()
        search_expr = f"(search={query})" if query else "(categoryPath.id=abcat0500000)"
        url = f"{self.BASE_URL}{search_expr}"
        params = {
            "apiKey": self.config.api_key or "",
            "format": "json",
            "pageSize": "20",
        }
        async with httpx.AsyncClient(transport=self._transport, timeout=10.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()

        offers = self.parse_payload(payload)
        self.freshness.last_synced_at = datetime.now(UTC)
        self.freshness.records_ingested = len(offers)
        self.freshness.last_error = None
        return offers
