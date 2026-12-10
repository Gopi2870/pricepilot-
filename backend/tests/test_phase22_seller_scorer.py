"""Tests for Phase 22 seller reputation and fulfillment scorer."""

from app.services.intelligence.seller_scorer import SellerMetrics, SellerReputationScorer


def test_seller_scorer_distinguishes_verified_partner_and_caution_sellers() -> None:
    scorer = SellerReputationScorer()

    partner = scorer.score(
        SellerMetrics(
            seller_name="AudioDirect Official",
            rating=4.8,
            review_count=1250,
            on_time_fulfillment_rate=0.98,
            return_window_days=30,
            is_authorized_reseller=True,
            dispute_rate=0.005,
        )
    )
    assert partner.tier == "verified_partner"
    assert partner.trust_score >= 0.85
    assert partner.flags == []

    risky = scorer.score(
        SellerMetrics(
            seller_name="FlyByNightDeals",
            rating=3.2,
            review_count=8,
            on_time_fulfillment_rate=0.75,
            return_window_days=7,
            is_authorized_reseller=False,
            dispute_rate=0.09,
        )
    )
    assert risky.tier == "caution"
    assert "elevated_dispute_rate" in risky.flags
    assert "low_review_volume" in risky.flags
