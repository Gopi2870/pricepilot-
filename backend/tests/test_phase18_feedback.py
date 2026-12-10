"""Tests for Phase 18 PR #58: feedback collection and profile updating."""

from decimal import Decimal

from pricepilot_ai.recommendations.feedback import FeedbackCollector, FeedbackSignal


def test_feedback_collector_updates_profile_and_computes_strategy_metrics() -> None:
    collector = FeedbackCollector()
    collector.record_impression("hybrid_personalized", count=10)
    collector.record_signal(
        FeedbackSignal(
            user_id="u1",
            product_id="p1",
            category="Headphones",
            brand="Sony",
            price=Decimal("300.00"),
            action="click",
            strategy="hybrid_personalized",
        )
    )
    collector.record_signal(
        FeedbackSignal(
            user_id="u1",
            product_id="p2",
            category="Headphones",
            brand="Sony",
            price=Decimal("250.00"),
            action="purchase",
            strategy="hybrid_personalized",
        )
    )
    collector.record_signal(
        FeedbackSignal(
            user_id="u1",
            product_id="p3",
            category="Laptops",
            brand="Dell",
            price=Decimal("1200.00"),
            action="dismiss",
            strategy="hybrid_personalized",
        )
    )

    profile = collector.update_user_profile("u1")
    assert profile.interaction_count == 3
    assert profile.category_affinities["headphones"] == 1.0
    assert "p3" in profile.dismissed_product_ids

    metrics = collector.strategy_report()["hybrid_personalized"]
    assert metrics.impressions == 10
    assert metrics.clicks == 2
    assert metrics.conversions == 1
    assert metrics.dismissals == 1
    assert metrics.ctr == 0.2
    assert metrics.conversion_rate == 0.1
