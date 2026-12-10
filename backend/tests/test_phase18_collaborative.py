"""Tests for Phase 18 PR #54: item-item collaborative filtering."""

from decimal import Decimal

from pricepilot_ai.recommendations.collaborative import ItemCollaborativeModel
from pricepilot_ai.recommendations.user_profiles import UserInteractionEvent


def _evt(user: str, product: str, event_type: str = "wishlist") -> UserInteractionEvent:
    return UserInteractionEvent(
        user_id=user,
        product_id=product,
        category="Headphones",
        brand="Sony",
        price=Decimal("250.00"),
        event_type=event_type,
    )


def test_collaborative_filtering_recommends_co_occurring_items() -> None:
    events = [
        _evt("u1", "p1", "purchase"),
        _evt("u1", "p2", "wishlist"),
        _evt("u2", "p1", "purchase"),
        _evt("u2", "p2", "purchase"),
        _evt("u3", "p1", "wishlist"),
        _evt("u4", "p3", "view"),
    ]
    model = ItemCollaborativeModel().fit(events)

    # u3 liked p1, so p2 (co-purchased with p1 by u1 and u2) should rank above unrelated p3
    recs = model.recommend_for_user("u3", ["p1", "p2", "p3"], limit=3)
    rec_ids = [r.product_id for r in recs]
    assert "p1" not in rec_ids
    assert rec_ids[0] == "p2"
    assert recs[0].supporting_neighbors >= 1

    # Cold-start user receives popularity fallback
    cold = model.recommend_for_user("brand-new", ["p1", "p2", "p3"], limit=3)
    assert len(cold) == 3
    assert all(r.supporting_neighbors == 0 for r in cold)
