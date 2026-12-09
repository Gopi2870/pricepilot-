"""Product Intelligence Engine for identification, normalization, matching, and scoring."""

from pricepilot_ai.product_intelligence.comparison import (
    ComparableProduct,
    ComparisonMatrix,
    SpecRow,
    build_comparison_matrix,
)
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
from pricepilot_ai.product_intelligence.similarity import (
    SimilarityBreakdown,
    attribute_similarity,
    char_ngram_cosine,
    compute_product_similarity,
    token_jaccard_similarity,
)
from pricepilot_ai.product_intelligence.spec_extractor import extract_specifications
from pricepilot_ai.product_intelligence.trend_analyzer import (
    PriceTrendSummary,
    analyze_price_trend,
)
from pricepilot_ai.product_intelligence.value_scorer import (
    ValueScoreResult,
    compute_value_score,
)
from pricepilot_ai.product_intelligence.variant_resolution import (
    VariantCompatibility,
    extract_variant_attributes,
    score_variant_compatibility,
)

__all__ = [
    "ComparableProduct",
    "ComparisonMatrix",
    "PriceTrendSummary",
    "ProductIdentity",
    "SimilarityBreakdown",
    "SpecRow",
    "ValueScoreResult",
    "VariantCompatibility",
    "analyze_price_trend",
    "attribute_similarity",
    "build_comparison_matrix",
    "canonicalize_brand",
    "char_ngram_cosine",
    "compute_product_similarity",
    "compute_value_score",
    "extract_asin",
    "extract_model_numbers",
    "extract_specifications",
    "extract_variant_attributes",
    "identify_product",
    "normalize_product_title",
    "score_variant_compatibility",
    "standardize_units",
    "strip_marketing_noise",
    "token_jaccard_similarity",
    "validate_gtin",
]
