"""Tests for Phase 18 PR #53: content-based filtering."""

from decimal import Decimal

from pricepilot_ai.recommendations.content_based import recommend_content_based
from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.recommendations.user_profiles import (
    UserInteractionEvent,
    build_user_preference_profile,
)


def test_content_based_recommendations_prioritize_similar_and_exclude_dismissed() -> None:
    candidates = [
        CandidateProduct(
            product_id="p1",
            slug="sony-xm5",
            title="Sony WH-1000XM5 Wireless Headphones",
            brand="Sony",
            category="Headphones",
            price=Decimal("328.00"),
            discount_percent=15.0,
            popularity_score=0.9,
            specs={"anc": "Yes"},
        ),
        CandidateProduct(
            product_id="p2",
            slug="sony-xm4",
            title="Sony WH-1000XM4 Wireless Noise Cancelling Headphones",
            brand="Sony",
            category="Headphones",
            price=Decimal("248.00"),
            discount_percent=20.0,
            popularity_score=0.88,
            specs={"anc": "Yes"},
        ),
        CandidateProduct(
            product_id="p3",
            slug="dell-xps",
            title="Dell XPS 15 Laptop",
            brand="Dell",
            category="Laptops",
            price=Decimal("1399.00"),
            discount_percent=10.0,
            popularity_score=0.85,
            specs={"ram": "16GB"},
        ),
        CandidateProduct(
            product_id="p4",
            slug="bose-qc",
            title="Bose QuietComfort Headphones",
            brand="Bose",
            category="Headphones",
            price=Decimal("299.00"),
            discount_percent=12.0,
            popularity_score=0.84,
            specs={"anc": "Yes"},
        ),
    ]

    profile = build_user_preference_profile(
        "u1",
        [
            UserInteractionEvent(
                user_id="u1",
                product_id="p1",
                category="Headphones",
                brand="Sony",
                price=Decimal("328.00"),
                event_type="wishlist",
            ),
            UserInteractionEvent(
                user_id="u1",
                product_id="p3",
                category="Laptops",
                brand="Dell",
                price=Decimal("1399.00"),
                event_type="dismiss",
            ),
        ],
    )

    recs = recommend_content_based(candidates, profile=profile, limit=3)
    rec_ids = [r.product_id for r in recs]
    assert "p1" not in rec_ids
    assert "p3" not in rec_ids
    assert rec_ids[0] == "p2"
    assert recs[0].score > recs[1].score
