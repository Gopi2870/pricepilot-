"""Tests for Phase 18 PR #51: user preference profiling."""

from decimal import Decimal

from pricepilot_ai.recommendations.user_profiles import (
    UserInteractionEvent,
    build_user_preference_profile,
)


def test_build_user_preference_profile_aggregates_affinities_and_price() -> None:
    events = [
        UserInteractionEvent(
            user_id="u1",
            product_id="p1",
            category="Headphones",
            brand="Sony",
            price=Decimal("300.00"),
            event_type="wishlist",
        ),
        UserInteractionEvent(
            user_id="u1",
            product_id="p2",
            category="Headphones",
            brand="Sony",
            price=Decimal("250.00"),
            event_type="alert",
        ),
        UserInteractionEvent(
            user_id="u1",
            product_id="p3",
            category="Laptops",
            brand="Dell",
            price=Decimal("1200.00"),
            event_type="dismiss",
        ),
    ]

    profile = build_user_preference_profile("u1", events)
    assert profile.category_affinities["headphones"] == 1.0
    assert "laptops" not in profile.category_affinities
    assert profile.brand_affinities["sony"] == 1.0
    assert profile.preferred_price_median == Decimal("275.00")
    assert "p3" in profile.dismissed_product_ids
    assert profile.price_sensitivity > 0.6


def test_build_user_preference_profile_handles_cold_start() -> None:
    profile = build_user_preference_profile("new-user", [])
    assert profile.interaction_count == 0
    assert profile.category_affinities == {}
    assert profile.preferred_price_median is None
