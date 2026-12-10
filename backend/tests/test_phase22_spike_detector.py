"""Tests for Phase 22 suspicious price spike and anchor inflation detector."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.services.intelligence.spike_detector import PricePoint, PriceSpikeDetector


def test_spike_detector_flags_pre_sale_spike_and_anchor_inflation() -> None:
    t0 = datetime(2026, 12, 1, tzinfo=UTC)
    history = [
        PricePoint(t0 + timedelta(days=0), Decimal("100.00")),
        PricePoint(t0 + timedelta(days=2), Decimal("102.00")),
        PricePoint(t0 + timedelta(days=4), Decimal("99.00")),
        PricePoint(t0 + timedelta(days=6), Decimal("145.00")),
        PricePoint(t0 + timedelta(days=7), Decimal("101.00")),
    ]

    detector = PriceSpikeDetector()
    report = detector.analyze(
        history,
        current_price=Decimal("99.00"),
        claimed_list_price=Decimal("159.00"),
    )
    assert report.suspicious is True
    assert report.anchor_inflation_detected is True
    assert report.pre_sale_spike_detected is True
    assert report.risk_score >= 0.9


def test_spike_detector_handles_insufficient_and_stable_history() -> None:
    t0 = datetime(2026, 12, 1, tzinfo=UTC)
    detector = PriceSpikeDetector()

    short = detector.analyze(
        [PricePoint(t0, Decimal("50.00"))],
        current_price=Decimal("50.00"),
    )
    assert short.suspicious is False
    assert "haven't collected enough price history" in short.summary

    stable = detector.analyze(
        [
            PricePoint(t0 + timedelta(days=i), Decimal("100.00"))
            for i in range(4)
        ],
        current_price=Decimal("95.00"),
        claimed_list_price=Decimal("110.00"),
    )
    assert stable.suspicious is False
    assert stable.risk_score == 0.0
