"""Slug, currency, and offer normalization helpers."""

from __future__ import annotations

import re
from decimal import Decimal

from pricepilot_data.providers.base import NormalizedOffer

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    """Convert arbitrary text into a clean lowercase URL slug."""
    cleaned = _NON_ALNUM.sub("-", text.strip().lower()).strip("-")
    return cleaned or "item"


def normalize_offer(offer: NormalizedOffer) -> NormalizedOffer:
    """Standardize whitespace, currency casing, slugs, and decimal precision."""
    offer.product_title = " ".join(offer.product_title.split())
    offer.product_slug = slugify(offer.product_slug or offer.product_title)
    offer.store_slug = slugify(offer.store_slug or offer.store_name)
    offer.brand_name = " ".join(offer.brand_name.split())
    offer.category_name = " ".join(offer.category_name.split())
    offer.currency = offer.currency.strip().upper()[:3]
    offer.price = offer.price.quantize(Decimal("0.01"))
    offer.shipping_cost = offer.shipping_cost.quantize(Decimal("0.01"))
    if offer.original_price is not None:
        offer.original_price = offer.original_price.quantize(Decimal("0.01"))
    if offer.msrp is not None:
        offer.msrp = offer.msrp.quantize(Decimal("0.01"))
    return offer
