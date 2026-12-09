"""Validation rules for normalized product offers."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from pricepilot_data.providers.base import NormalizedOffer


@dataclass(slots=True)
class ValidationResult:
    """Summary of valid and rejected offers from a batch."""

    valid: list[NormalizedOffer] = field(default_factory=list)
    rejected_reasons: list[str] = field(default_factory=list)


def validate_offer(offer: NormalizedOffer) -> str | None:
    """Return an error reason if an offer is invalid, or None if valid."""
    if not offer.product_title or len(offer.product_title) < 2:
        return f"Offer {offer.external_product_id}: missing product title"
    if not offer.variant_sku:
        return f"Offer {offer.external_product_id}: missing variant SKU"
    if offer.price < Decimal("0.00"):
        return f"Offer {offer.external_product_id}: negative price {offer.price}"
    if offer.shipping_cost < Decimal("0.00"):
        return f"Offer {offer.external_product_id}: negative shipping cost {offer.shipping_cost}"
    if not offer.product_url.startswith(("http://", "https://")):
        return f"Offer {offer.external_product_id}: invalid product URL"
    return None


def validate_offers(offers: list[NormalizedOffer]) -> ValidationResult:
    """Partition offers into valid and rejected lists."""
    result = ValidationResult()
    for offer in offers:
        reason = validate_offer(offer)
        if reason is None:
            result.valid.append(offer)
        else:
            result.rejected_reasons.append(reason)
    return result
