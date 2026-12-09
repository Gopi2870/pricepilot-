"""Product Intelligence Engine for identification, normalization, matching, and scoring."""

from pricepilot_ai.product_intelligence.identification import (
    ProductIdentity,
    extract_asin,
    extract_model_numbers,
    identify_product,
    validate_gtin,
)
from pricepilot_ai.product_intelligence.normalization import (
    canonicalize_brand,
    normalize_product_title,
    standardize_units,
    strip_marketing_noise,
)

__all__ = [
    "ProductIdentity",
    "canonicalize_brand",
    "extract_asin",
    "extract_model_numbers",
    "identify_product",
    "normalize_product_title",
    "standardize_units",
    "strip_marketing_noise",
    "validate_gtin",
]
