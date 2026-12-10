"""Tests for Phase 18 PR #52: product feature embeddings."""

from decimal import Decimal

import numpy as np
from pricepilot_ai.recommendations.embeddings import (
    build_product_embedding_index,
    cosine_similarity_vectors,
    find_similar_products,
)
from pricepilot_ai.recommendations.recommender import CandidateProduct


def test_product_embeddings_rank_same_category_higher_than_unrelated() -> None:
    candidates = [
        CandidateProduct(
            product_id="p1",
            slug="sony-xm5",
            title="Sony WH-1000XM5 Wireless Noise Cancelling Headphones",
            brand="Sony",
            category="Headphones",
            price=Decimal("328.00"),
            discount_percent=15.0,
            popularity_score=0.9,
            specs={"anc": "Yes", "battery": "30h"},
        ),
        CandidateProduct(
            product_id="p2",
            slug="bose-qc-ultra",
            title="Bose QuietComfort Ultra Wireless Noise Cancelling Headphones",
            brand="Bose",
            category="Headphones",
            price=Decimal("379.00"),
            discount_percent=10.0,
            popularity_score=0.88,
            specs={"anc": "Yes", "battery": "24h"},
        ),
        CandidateProduct(
            product_id="p3",
            slug="lg-c3-oled",
            title="LG C3 65-inch 4K OLED Smart TV",
            brand="LG",
            category="TVs",
            price=Decimal("1599.00"),
            discount_percent=20.0,
            popularity_score=0.85,
            specs={"panel": "OLED", "resolution": "4K"},
        ),
    ]

    index = build_product_embedding_index(candidates)
    assert index.vectors.shape[0] == 3
    assert np.allclose(np.linalg.norm(index.vectors, axis=1), 1.0, atol=1e-5)

    sims = find_similar_products(index, "p1", top_k=2)
    assert sims[0][0] == "p2"
    assert sims[0][1] > sims[1][1]
    assert cosine_similarity_vectors(index.vectors[0], index.vectors[0]) == 1.0
