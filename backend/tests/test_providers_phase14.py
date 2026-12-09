"""Tests for Phase 14 real retail provider adapters, CSV feeds, registry, and variant matching."""

from __future__ import annotations

from decimal import Decimal

import httpx
import pytest
from pricepilot_data.matching.variant_matcher import (
    ExistingVariantCandidate,
    match_variant,
)
from pricepilot_data.providers.affiliate_csv import parse_affiliate_csv_feed
from pricepilot_data.providers.base import ProviderError
from pricepilot_data.providers.bestbuy import BestBuyProvider
from pricepilot_data.providers.ebay import EbayBrowseProvider
from pricepilot_data.providers.registry import ProviderRegistry
from pricepilot_data.providers.simulated import SimulatedCatalogProvider


async def test_bestbuy_provider_requires_key_and_parses_mock_http() -> None:
    unconfigured = BestBuyProvider(api_key=None)
    with pytest.raises(ProviderError):
        await unconfigured.fetch_offers("headphones")

    def handler(request: httpx.Request) -> httpx.Response:
        assert "api.bestbuy.com" in str(request.url)
        return httpx.Response(
            200,
            json={
                "products": [
                    {
                        "sku": 6505727,
                        "name": "Sony WH-1000XM5",
                        "salePrice": 329.99,
                        "regularPrice": 399.99,
                        "shippingCost": 0.0,
                        "manufacturer": "Sony",
                        "upc": "027242923737",
                        "onlineAvailability": True,
                        "categoryPath": [{"name": "Headphones"}],
                    }
                ]
            },
        )

    provider = BestBuyProvider(api_key="test-key", transport=httpx.MockTransport(handler))
    offers = await provider.fetch_offers("sony")
    assert len(offers) == 1
    assert offers[0].price == Decimal("329.99")
    assert offers[0].gtin == "027242923737"
    assert offers[0].is_simulated is False


async def test_ebay_provider_parses_mock_http() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer test-token"
        return httpx.Response(
            200,
            json={
                "itemSummaries": [
                    {
                        "itemId": "v1|12345|0",
                        "title": "Dell UltraSharp U2723QE",
                        "price": {"value": "479.00", "currency": "USD"},
                        "shippingOptions": [{"shippingCost": {"value": "0.00"}}],
                        "seller": {"username": "tech_outlet"},
                        "itemWebUrl": "https://www.ebay.com/itm/12345",
                    }
                ]
            },
        )

    provider = EbayBrowseProvider(bearer_token="test-token", transport=httpx.MockTransport(handler))
    offers = await provider.fetch_offers("dell monitor")
    assert len(offers) == 1
    assert offers[0].store_slug == "ebay"
    assert offers[0].price == Decimal("479.00")


def test_affiliate_csv_parser_and_variant_matcher() -> None:
    csv_data = (
        "external_id,title,brand,category,sku,gtin,price,original_price,shipping_cost,product_url\n"
        "WMT-100,Sony WH-1000XM5 Wireless Headphones,Sony,Headphones,SONY-XM5,027242923737,328.00,399.99,0.00,https://walmart.example.com/100\n"
    )
    offers = parse_affiliate_csv_feed(
        csv_data,
        store_name="Walmart",
        store_slug="walmart",
        store_domain="walmart.com",
    )
    assert len(offers) == 1
    assert offers[0].gtin == "027242923737"

    candidates = [
        ExistingVariantCandidate(
            variant_id="var-1",
            sku="SONY-XM5-BLK",
            title="Sony WH-1000XM5 Wireless Headphones",
            gtin="027242923737",
        )
    ]
    matched = match_variant(
        title=offers[0].product_title,
        sku=offers[0].variant_sku,
        gtin=offers[0].gtin,
        mpn=None,
        candidates=candidates,
    )
    assert matched.variant_id == "var-1"
    assert matched.match_method == "gtin"
    assert matched.confidence == 1.0


def test_provider_registry_health_report() -> None:
    registry = ProviderRegistry()
    registry.register(SimulatedCatalogProvider())
    registry.register(BestBuyProvider(api_key=None))
    report = registry.health_report()
    assert len(report) == 2
    assert report[0].is_configured is True
    assert report[1].is_configured is False
