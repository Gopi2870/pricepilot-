"""Tests for Phase 22 weekly price-drop and wishlist digest builder."""

from decimal import Decimal

from app.services.notifications.digest_builder import (
    TrackedDigestItem,
    WeeklyDigestBuilder,
)


def test_weekly_digest_summarizes_drops_and_target_hits() -> None:
    builder = WeeklyDigestBuilder()
    digest = builder.build(
        user_name="Alex Morgan",
        items=[
            TrackedDigestItem(
                product_title="Studio Headphones",
                product_slug="studio-headphones",
                previous_price=Decimal("249.00"),
                current_price=Decimal("199.00"),
                target_price=Decimal("200.00"),
                store_name="AudioDirect",
            ),
            TrackedDigestItem(
                product_title="4K Monitor",
                product_slug="4k-monitor",
                previous_price=Decimal("399.00"),
                current_price=Decimal("399.00"),
                target_price=Decimal("350.00"),
            ),
        ],
    )

    assert digest.price_drop_count == 1
    assert digest.target_hits_count == 1
    assert digest.total_potential_savings == Decimal("50.00")
    assert "Hi Alex" in digest.headline
    assert len(digest.highlights) == 1


def test_weekly_digest_handles_empty_watchlist_gracefully() -> None:
    builder = WeeklyDigestBuilder()
    digest = builder.build(user_name="Sam", items=[])
    assert digest.price_drop_count == 0
    assert "aren't tracking any products yet" in digest.headline
