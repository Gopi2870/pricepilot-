"""Authorized eBay Browse API provider adapter."""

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


class EbayBrowseProvider(RetailProvider):
    """Fetches product offers from the official eBay Browse API."""

    BASE_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"

    def __init__(
        self,
        bearer_token: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(
            ProviderAuthConfig(
                provider_key="ebay_browse",
                display_name="eBay Browse API",
                api_key=bearer_token,
                requests_per_second=5.0,
                max_retries=2,
                freshness_ttl_minutes=60,
            )
        )
        self._transport = transport

    def parse_payload(self, payload: dict[str, Any]) -> list[NormalizedOffer]:
        now = datetime.now(UTC)
        offers: list[NormalizedOffer] = []
        for item in payload.get("itemSummaries", []):
            item_id = str(item.get("itemId", "")).strip()
            title = str(item.get("title", "")).strip()
            price_obj = item.get("price") or {}
            if not item_id or not title or "value" not in price_obj:
                continue

            price = Decimal(str(price_obj["value"]))
            currency = str(price_obj.get("currency", "USD"))
            shipping_opts = item.get("shippingOptions") or []
            shipping = Decimal("0.00")
            if shipping_opts and isinstance(shipping_opts[0].get("shippingCost"), dict):
                shipping = Decimal(str(shipping_opts[0]["shippingCost"].get("value", "0.00")))

            seller = item.get("seller") or {}
            offers.append(
                NormalizedOffer(
                    external_product_id=item_id,
                    store_name="eBay",
                    store_slug="ebay",
                    store_domain="ebay.com",
                    provider_key=self.config.provider_key,
                    seller_name=str(seller.get("username", "eBay Seller")),
                    seller_external_id=str(seller.get("username", "ebay-seller")),
                    seller_is_official=False,
                    product_title=title,
                    product_slug="",
                    brand_name=str(item.get("brand") or "Unknown"),
                    category_name="Marketplace",
                    variant_sku=f"EBAY-{item_id}",
                    variant_title=title,
                    currency=currency,
                    price=price,
                    original_price=None,
                    shipping_cost=shipping,
                    in_stock=True,
                    stock_label="Available on eBay",
                    product_url=str(item.get("itemWebUrl") or f"https://www.ebay.com/itm/{item_id}"),
                    image_url=(item.get("image") or {}).get("imageUrl"),
                    specs={"condition": item.get("condition", "New")},
                    attributes={},
                    observed_at=now,
                    source_attribution="ebay-browse-api",
                    is_simulated=False,
                )
            )
        return offers

    async def fetch_offers(self, query: str | None = None) -> list[NormalizedOffer]:
        if not self.config.is_configured:
            raise ProviderError("eBay Browse API bearer token is not configured.")

        await self.rate_limiter.acquire()
        headers = {"Authorization": f"Bearer {self.config.api_key}"}
        params = {"q": query or "wireless headphones", "limit": "20"}

        async with httpx.AsyncClient(transport=self._transport, timeout=10.0) as client:
            response = await client.get(self.BASE_URL, headers=headers, params=params)
            response.raise_for_status()
            payload = response.json()

        offers = self.parse_payload(payload)
        self.freshness.last_synced_at = datetime.now(UTC)
        self.freshness.records_ingested = len(offers)
        self.freshness.last_error = None
        return offers
