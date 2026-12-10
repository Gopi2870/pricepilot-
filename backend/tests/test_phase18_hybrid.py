"""Tests for Phase 18 PR #55: adaptive hybrid recommendation engine."""

from decimal import Decimal

from pricepilot_ai.recommendations.collaborative import ItemCollaborativeModel
from pricepilot_ai.recommendations.hybrid import recommend_hybrid
from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.recommendations.user_profiles import (
    UserInteractionEvent,
    build_user_preference_profile,
)


def test_recommend_hybrid_combines_content_collaborative_and_deal_scores() -> None:
    candidates = [
        CandidateProduct(
            product_id="p1",
            slug="sony-xm5",
            title="Sony WH-1000XM5 Wireless Headphones",
            brand="Sony",
            category="Headphones",
            price=Decimal("328.00"),
            discount_percent=15.0,
            popularity_score=0.92,
            specs={"anc": "Yes"},
        ),
        CandidateProduct(
            product_id="p2",
            slug="sony-xm4",
            title="Sony WH-1000XM4 Wireless Headphones",
            brand="Sony",
            category="Headphones",
            price=Decimal("248.00"),
            discount_percent=25.0,
            popularity_score=0.90,
            specs={"anc": "Yes"},
        ),
        CandidateProduct(
            product_id="p3",
            slug="acer-monitor",
            title="Acer Nitro 27 Monitor",
            brand="Acer",
            category="Monitors",
            price=Decimal("229.00"),
            discount_percent=10.0,
            popularity_score=0.70,
            specs={"refresh": "144Hz"},
        ),
    ]

    events = [
        UserInteractionEvent("u1", "p1", "Headphones", "Sony", Decimal("328.00"), "purchase"),
        UserInteractionEvent("u1", "p2", "Headphones", "Sony", Decimal("248.00"), "wishlist"),
        UserInteractionEvent("u2", "p1", "Headphones", "Sony", Decimal("328.00"), "wishlist"),
        UserInteractionEvent("u2", "p1", "Headphones", "Sony", Decimal("328.00"), "view"),
        UserInteractionEvent("u2", "p1", "Headphones", "Sony", Decimal("328.00"), "alert"),
    ]
    profile_u2 = build_user_preference_profile("u2", events)
    collab = ItemCollaborativeModel().fit(events)

    recs = recommend_hybrid(
        candidates,
        user_id="u2",
        profile=profile_u2,
        collab_model=collab,
        limit=3,
    )
    assert recs[0].product_id == "p2"
    assert recs[0].strategy == "hybrid_personalized"
    assert recs[0].collaborative_score > 0.0
    assert recs[0].content_score > 0.0
