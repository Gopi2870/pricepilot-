"""Tests for Phase 16 PR #37: walk-forward evaluation and backtesting."""

from datetime import UTC, datetime, timedelta

from pricepilot_ai.forecasting.evaluation import (
    compute_regression_metrics,
    walk_forward_backtest,
)
from pricepilot_ai.forecasting.forecaster import PricePoint


def test_compute_regression_metrics_exact_values() -> None:
    metrics = compute_regression_metrics(
        actuals=[100.0, 110.0],
        predictions=[102.0, 108.0],
        previous_actuals=[95.0, 100.0],
    )
    assert metrics.mae == 2.0
    assert metrics.rmse == 2.0
    assert metrics.directional_accuracy == 1.0
    assert metrics.sample_count == 2


def test_walk_forward_backtest_ranks_four_models() -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    points = [
        PricePoint(
            observed_at=base + timedelta(days=i),
            price=300.0 - 0.6 * i + (2.0 if i % 7 == 0 else 0.0),
        )
        for i in range(26)
    ]

    report = walk_forward_backtest(
        points,
        horizon_days=5,
        min_train_size=14,
        step_size=3,
    )
    assert report.horizon_days == 5
    assert len(report.leaderboard) == 4
    assert report.winner_model == report.leaderboard[0].model_name
    assert report.leaderboard[0].metrics.rmse <= report.leaderboard[-1].metrics.rmse
