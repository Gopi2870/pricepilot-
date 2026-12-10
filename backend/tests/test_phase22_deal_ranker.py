"""Tests for Phase 22 composite deal ranking engine."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.services.intelligence.deal_ranker import DealCandidate, DealRankingEngine


def test_deal_ranker_promotes_genuine_deals_and_filters_expired() -> None:
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    engine = DealRankingEngine()

    candidates = [
        DealCandidate(
            deal_id="d-expired",
            title="Expired Deal",
            current_price=Decimal("50.00"),
            typical_price=Decimal("100.00"),
            expires_at=now - timedelta(hours=1),
        ),
        DealCandidate(
            deal_id="d-suspicious",
            title="Inflated Markdown",
            current_price=Decimal("70.00"),
            typical_price=Decimal("100.00"),
            seller_trust_score=0.90,
            suspicious_spike=True,
        ),
        DealCandidate(
            deal_id="d-genuine",
            title="Genuine Headphone Deal",
            current_price=Decimal("140.00"),
            typical_price=Decimal("200.00"),
            seller_trust_score=0.95,
            suspicious_spike=False,
            expires_at=now + timedelta(hours=12),
            popularity_score=0.8,
        ),
    ]

    ranked = engine.rank(candidates, now=now)
    assert [r.deal_id for r in ranked] == ["d-genuine", "d-suspicious"]
    assert ranked[0].is_verified_deal is True
    assert ranked[0].badge == "Top Verified Deal"
    assert ranked[1].is_verified_deal is False
    assert ranked[1].badge == "Price Check"
