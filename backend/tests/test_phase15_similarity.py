"""Unit tests for Phase 15 product similarity matching."""

from __future__ import annotations

from pricepilot_ai.product_intelligence import (
    char_ngram_cosine,
    compute_product_similarity,
    token_jaccard_similarity,
)


def test_token_and_ngram_similarity_metrics() -> None:
    assert token_jaccard_similarity("Sony WH-1000XM5 Black", "Sony WH-1000XM5 Black") == 1.0
    assert char_ngram_cosine("MacBook Air M3", "MacBook Air M3") > 0.99
    assert token_jaccard_similarity("Dell Monitor", "Sony Headphones") == 0.0


def test_compute_product_similarity_matches_same_product_and_rejects_different() -> None:
    same = compute_product_similarity(
        title_a="Sony WH-1000XM5 Wireless Noise Canceling Headphones",
        title_b="WH-1000XM5 Wireless Headphones [Brand New]",
        brand_a="Sony Corporation",
        brand_b="Sony",
        attrs_a={"color": "Black"},
        attrs_b={"color": "Black"},
    )
    assert same.brand_match is True
    assert same.overall_score >= 0.72
    assert same.is_likely_same_product is True

    different = compute_product_similarity(
        title_a="Sony WH-1000XM5 Wireless Headphones",
        title_b="Apple MacBook Air 13-inch M3",
        brand_a="Sony",
        brand_b="Apple",
    )
    assert different.brand_match is False
    assert different.is_likely_same_product is False
