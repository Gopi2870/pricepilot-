"""Tests for Phase 16 PR #33: baseline forecasting models."""

from pricepilot_ai.forecasting.baselines import (
    holt_linear_forecast,
    moving_average_forecast,
    naive_last_forecast,
    run_all_baselines,
    seasonal_naive_forecast,
)


def test_baselines_capture_level_and_trend() -> None:
    # Steady downward trend
    prices = [200.0 - i * 2.0 for i in range(20)]

    naive = naive_last_forecast(prices, horizon_days=7)
    assert naive.point_forecast == 162.0
    assert len(naive.predictions) == 7

    ma = moving_average_forecast(prices, window=5, horizon_days=7)
    assert ma.point_forecast > naive.point_forecast

    holt = holt_linear_forecast(prices, horizon_days=7)
    assert holt.point_forecast < naive.point_forecast

    seasonal = seasonal_naive_forecast(prices, season_length=7, horizon_days=14)
    assert len(seasonal.predictions) == 14


def test_run_all_baselines_returns_four_models() -> None:
    prices = [100.0, 102.0, 99.0, 101.0, 103.0, 100.0, 98.0, 100.0]
    outputs = run_all_baselines(prices, horizon_days=10)
    assert set(outputs.keys()) == {
        "naive_last",
        "moving_average_7",
        "seasonal_naive_7",
        "holt_linear_damped",
    }
    for forecast in outputs.values():
        assert len(forecast.predictions) == 10
        assert forecast.point_forecast > 0
