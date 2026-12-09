"""Clearly labeled simulated development catalog provider."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from pricepilot_data.providers.base import (
    NormalizedOffer,
    ProviderAuthConfig,
    RetailProvider,
)


class SimulatedCatalogProvider(RetailProvider):
    """Provides deterministic, clearly labeled simulated offers for local development."""

    def __init__(self) -> None:
        super().__init__(
            ProviderAuthConfig(
                provider_key="simulated_dev",
                display_name="Simulated Development Catalog",
                api_key="dev-simulated",
                requests_per_second=100.0,
                freshness_ttl_minutes=60,
            )
        )

    async def fetch_offers(self, query: str | None = None) -> list[NormalizedOffer]:
        await self.rate_limiter.acquire()
        now = datetime.now(UTC)

        def build_history(base: Decimal, deltas: list[int]) -> list[tuple[datetime, Decimal]]:
            points: list[tuple[datetime, Decimal]] = []
            for idx, delta in enumerate(deltas):
                observed = now - timedelta(days=(len(deltas) - idx) * 3)
                points.append((observed, (base + Decimal(delta)).quantize(Decimal("0.01"))))
            return points

        catalog: list[NormalizedOffer] = [
            NormalizedOffer(
                external_product_id="SIM-BBY-XM5",
                store_name="BestBuy (Simulated)",
                store_slug="bestbuy-sim",
                store_domain="bestbuy.example.com",
                provider_key=self.config.provider_key,
                seller_name="BestBuy Official",
                seller_external_id="bby-official",
                seller_is_official=True,
                product_title="Sony WH-1000XM5 Wireless Noise-Canceling Headphones",
                product_slug="sony-wh-1000xm5",
                brand_name="Sony",
                category_name="Headphones",
                variant_sku="SONY-XM5-BLK",
                variant_title="Midnight Black",
                currency="USD",
                price=Decimal("328.00"),
                original_price=Decimal("399.99"),
                shipping_cost=Decimal("0.00"),
                in_stock=True,
                stock_label="In stock (Simulated)",
                product_url="https://bestbuy.example.com/sony-wh-1000xm5",
                image_url=None,
                specs={"battery_hours": 30, "bluetooth": "5.2", "anc": True},
                attributes={"color": "Black"},
                observed_at=now,
                source_attribution="simulated-dev-feed",
                is_simulated=True,
                gtin="027242923737",
                msrp=Decimal("399.99"),
                historical_prices=build_history(
                    Decimal("349.00"), [50, 45, 30, 30, 15, 0, -10, -21]
                ),
            ),
            NormalizedOffer(
                external_product_id="SIM-AMZ-XM5",
                store_name="Amazon (Simulated)",
                store_slug="amazon-sim",
                store_domain="amazon.example.com",
                provider_key=self.config.provider_key,
                seller_name="Amazon Retail",
                seller_external_id="amz-retail",
                seller_is_official=True,
                product_title="Sony WH-1000XM5 Wireless Noise-Canceling Headphones",
                product_slug="sony-wh-1000xm5",
                brand_name="Sony",
                category_name="Headphones",
                variant_sku="SONY-XM5-BLK",
                variant_title="Midnight Black",
                currency="USD",
                price=Decimal("334.99"),
                original_price=Decimal("399.99"),
                shipping_cost=Decimal("0.00"),
                in_stock=True,
                stock_label="Ships today (Simulated)",
                product_url="https://amazon.example.com/sony-wh-1000xm5",
                image_url=None,
                specs={"battery_hours": 30, "bluetooth": "5.2", "anc": True},
                attributes={"color": "Black"},
                observed_at=now,
                source_attribution="simulated-dev-feed",
                is_simulated=True,
                gtin="027242923737",
                msrp=Decimal("399.99"),
                historical_prices=build_history(
                    Decimal("355.00"), [44, 40, 25, 20, 10, -5, -15, -20]
                ),
            ),
            NormalizedOffer(
                external_product_id="SIM-WMT-AIRM3",
                store_name="Walmart (Simulated)",
                store_slug="walmart-sim",
                store_domain="walmart.example.com",
                provider_key=self.config.provider_key,
                seller_name="Walmart Direct",
                seller_external_id="wmt-direct",
                seller_is_official=True,
                product_title="Apple MacBook Air 13-inch M3 (16GB / 256GB)",
                product_slug="apple-macbook-air-13-m3",
                brand_name="Apple",
                category_name="Laptops",
                variant_sku="APL-MBA13-M3-16-256",
                variant_title="Midnight / 16GB / 256GB",
                currency="USD",
                price=Decimal("949.00"),
                original_price=Decimal("1099.00"),
                shipping_cost=Decimal("0.00"),
                in_stock=True,
                stock_label="In stock (Simulated)",
                product_url="https://walmart.example.com/macbook-air-m3",
                image_url=None,
                specs={
                    "chip": "M3",
                    "ram_gb": 16,
                    "storage_gb": 256,
                    "display": "13.6 Liquid Retina",
                },
                attributes={"color": "Midnight", "ram": "16GB", "storage": "256GB"},
                observed_at=now,
                source_attribution="simulated-dev-feed",
                is_simulated=True,
                gtin="195949112233",
                msrp=Decimal("1099.00"),
                historical_prices=build_history(
                    Decimal("999.00"), [100, 100, 50, 50, 0, -20, -30, -50]
                ),
            ),
            NormalizedOffer(
                external_product_id="SIM-TGT-DEL27",
                store_name="Target (Simulated)",
                store_slug="target-sim",
                store_domain="target.example.com",
                provider_key=self.config.provider_key,
                seller_name="Target Electronics",
                seller_external_id="tgt-elec",
                seller_is_official=True,
                product_title="Dell UltraSharp 27 4K USB-C Hub Monitor (U2723QE)",
                product_slug="dell-ultrasharp-27-4k-u2723qe",
                brand_name="Dell",
                category_name="Monitors",
                variant_sku="DELL-U2723QE",
                variant_title="27-inch 4K IPS Black",
                currency="USD",
                price=Decimal("479.99"),
                original_price=Decimal("579.99"),
                shipping_cost=Decimal("12.99"),
                in_stock=True,
                stock_label="3 left online (Simulated)",
                product_url="https://target.example.com/dell-u2723qe",
                image_url=None,
                specs={"resolution": "3840x2160", "panel": "IPS Black", "usb_c_pd_watts": 90},
                attributes={"size": "27 inch"},
                observed_at=now,
                source_attribution="simulated-dev-feed",
                is_simulated=True,
                gtin="884116412345",
                msrp=Decimal("579.99"),
                historical_prices=build_history(
                    Decimal("519.99"), [60, 40, 40, 20, 10, 0, -25, -40]
                ),
            ),
        ]

        if query:
            q = query.strip().lower()
            catalog = [
                item
                for item in catalog
                if q in item.product_title.lower()
                or q in item.brand_name.lower()
                or q in item.category_name.lower()
            ]

        self.freshness.last_synced_at = now
        self.freshness.records_ingested = len(catalog)
        return catalog
