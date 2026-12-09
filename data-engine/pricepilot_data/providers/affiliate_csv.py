"""Parser for authorized affiliate CSV product feeds."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime
from decimal import Decimal

from pricepilot_data.providers.base import NormalizedOffer


def parse_affiliate_csv_feed(
    csv_text: str,
    *,
    store_name: str,
    store_slug: str,
    store_domain: str,
    provider_key: str = "affiliate_csv",
) -> list[NormalizedOffer]:
    """Parse an authorized partner CSV feed into NormalizedOffer records."""
    now = datetime.now(UTC)
    reader = csv.DictReader(io.StringIO(csv_text))
    offers: list[NormalizedOffer] = []

    for row in reader:
        ext_id = (row.get("external_id") or "").strip()
        title = (row.get("title") or "").strip()
        price_str = (row.get("price") or "").strip()
        url = (row.get("product_url") or "").strip()
        if not ext_id or not title or not price_str or not url:
            continue

        orig_str = (row.get("original_price") or "").strip()
        ship_str = (row.get("shipping_cost") or "0.00").strip()
        offers.append(
            NormalizedOffer(
                external_product_id=ext_id,
                store_name=store_name,
                store_slug=store_slug,
                store_domain=store_domain,
                provider_key=provider_key,
                seller_name=store_name,
                seller_external_id=f"{store_slug}-official",
                seller_is_official=True,
                product_title=title,
                product_slug="",
                brand_name=(row.get("brand") or "Unknown").strip(),
                category_name=(row.get("category") or "General").strip(),
                variant_sku=(row.get("sku") or ext_id).strip(),
                variant_title=(row.get("variant_title") or title).strip(),
                currency=(row.get("currency") or "USD").strip().upper(),
                price=Decimal(price_str),
                original_price=Decimal(orig_str) if orig_str else None,
                shipping_cost=Decimal(ship_str),
                in_stock=(row.get("in_stock") or "true").strip().lower() == "true",
                stock_label="In stock",
                product_url=url,
                image_url=None,
                specs={},
                attributes={},
                observed_at=now,
                source_attribution=f"affiliate-csv:{store_slug}",
                is_simulated=False,
                gtin=(row.get("gtin") or "").strip() or None,
            )
        )
    return offers
