"""Tests for Phase 16 PR #38: prediction confidence calibration."""

from pricepilot_ai.forecasting.confidence import calibrate_confidence_and_advice


def test_confidence_recommends_wait_on_expected_drop() -> None:
    result = calibrate_confidence_and_advice(
        current_price=300.0,
        predicted_price=275.0,
        horizon_days=14,
        history_count=35,
        ensemble_std=2.5,
        residual_mae=3.0,
        coverage_ratio=0.95,
    )
    assert result.recommendation_action == "wait"
    assert result.confidence_score >= 0.65
    assert result.lower_bound < result.upper_bound
    assert "Waiting" in result.explanation


def test_confidence_recommends_buy_now_on_expected_increase() -> None:
    result = calibrate_confidence_and_advice(
        current_price=200.0,
        predicted_price=220.0,
        horizon_days=7,
        history_count=30,
        ensemble_std=1.5,
    )
    assert result.recommendation_action == "buy_now"
    assert result.risk_level in {"low", "moderate"}


def test_confidence_degrades_on_sparse_noisy_history() -> None:
    result = calibrate_confidence_and_advice(
        current_price=100.0,
        predicted_price=101.0,
        horizon_days=30,
        history_count=6,
        ensemble_std=18.0,
        coverage_ratio=0.4,
    )
    assert result.recommendation_action == "neutral"
    assert result.risk_level == "high"
    assert result.confidence_score <= 0.55
