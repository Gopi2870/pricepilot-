"""Product Intelligence Engine for identification, normalization, matching, and scoring."""

from pricepilot_ai.product_intelligence.identification import (
    ProductIdentity,
    extract_asin,
    extract_model_numbers,
    identify_product,
    validate_gtin,
)

__all__ = [
    "ProductIdentity",
    "extract_asin",
    "extract_model_numbers",
    "identify_product",
    "validate_gtin",
]
