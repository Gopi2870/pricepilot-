"""Product similarity matching using token Jaccard, char n-gram cosine, and attributes."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from pricepilot_ai.product_intelligence.normalization import (
    canonicalize_brand,
    normalize_product_title,
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True, slots=True)
class SimilarityBreakdown:
    """Detailed similarity scores between two product listings."""

    overall_score: float
    token_jaccard: float
    ngram_cosine: float
    brand_match: bool
    attribute_score: float
    is_likely_same_product: bool


def token_jaccard_similarity(text_a: str, text_b: str) -> float:
    """Compute Jaccard similarity over alphanumeric tokens."""
    tokens_a = set(_TOKEN_RE.findall(text_a.lower()))
    tokens_b = set(_TOKEN_RE.findall(text_b.lower()))
    if not tokens_a and not tokens_b:
        return 1.0
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def char_ngram_cosine(text_a: str, text_b: str, n: int = 3) -> float:
    """Compute cosine similarity over character n-grams."""
    a = " ".join(text_a.lower().split())
    b = " ".join(text_b.lower().split())
    if len(a) < n or len(b) < n:
        return 1.0 if a == b else 0.0

    counts_a = Counter(a[i : i + n] for i in range(len(a) - n + 1))
    counts_b = Counter(b[i : i + n] for i in range(len(b) - n + 1))
    dot = sum(counts_a[k] * counts_b[k] for k in counts_a.keys() & counts_b.keys())
    norm_a = math.sqrt(sum(v * v for v in counts_a.values()))
    norm_b = math.sqrt(sum(v * v for v in counts_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def attribute_similarity(
    attrs_a: dict[str, object] | None,
    attrs_b: dict[str, object] | None,
) -> float:
    """Compute exact-match ratio across shared attribute keys."""
    if not attrs_a or not attrs_b:
        return 0.5
    shared_keys = set(attrs_a.keys()) & set(attrs_b.keys())
    if not shared_keys:
        return 0.5
    matches = sum(
        1
        for k in shared_keys
        if str(attrs_a[k]).strip().lower() == str(attrs_b[k]).strip().lower()
    )
    return matches / len(shared_keys)


def compute_product_similarity(
    *,
    title_a: str,
    title_b: str,
    brand_a: str | None = None,
    brand_b: str | None = None,
    attrs_a: dict[str, object] | None = None,
    attrs_b: dict[str, object] | None = None,
    match_threshold: float = 0.72,
) -> SimilarityBreakdown:
    """Compute weighted overall similarity between two product listings."""
    norm_a = normalize_product_title(title_a, brand=brand_a)
    norm_b = normalize_product_title(title_b, brand=brand_b)

    jaccard = token_jaccard_similarity(norm_a, norm_b)
    cosine = char_ngram_cosine(norm_a, norm_b)
    attr = attribute_similarity(attrs_a, attrs_b)

    cb_a = canonicalize_brand(brand_a).lower()
    cb_b = canonicalize_brand(brand_b).lower()
    brand_match = bool(cb_a and cb_b and cb_a == cb_b)
    brand_bonus = 0.12 if brand_match else (-0.15 if (cb_a and cb_b) else 0.0)

    overall = max(
        0.0,
        min(1.0, 0.45 * jaccard + 0.35 * cosine + 0.20 * attr + brand_bonus),
    )
    return SimilarityBreakdown(
        overall_score=round(overall, 4),
        token_jaccard=round(jaccard, 4),
        ngram_cosine=round(cosine, 4),
        brand_match=brand_match,
        attribute_score=round(attr, 4),
        is_likely_same_product=overall >= match_threshold,
    )
