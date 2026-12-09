"""Tests for Phase 16 PR #36: seasonal decomposition and ensemble combiner."""

import math

from pricepilot_ai.forecasting.timeseries_model import (
    SeasonalAutoregressiveForecaster,
    combine_forecasts,
    decompose_additive_series,
)


def test_seasonal_decomposition_and_ar_forecaster() -> None:
    # 28 days with weekly seasonality and mild downward trend
    prices = [
        200.0 - 0.5 * i + 6.0 * math.sin(2.0 * math.pi * i / 7.0)
        for i in range(28)
    ]

    decomp = decompose_additive_series(prices, period=7)
    assert len(decomp.trend) == 28
    assert decomp.seasonal_strength > 0.3

    model = SeasonalAutoregressiveForecaster(period=7, lags=4)
    model.fit(prices)
    forecast = model.predict(horizon_days=7)
    assert len(forecast.predictions) == 7
    assert forecast.trend_slope_per_day < 0.0


def test_combine_forecasts_computes_weighted_average_and_std() -> None:
    preds = {
        "rf": [100.0, 102.0, 104.0],
        "xgb": [96.0, 98.0, 100.0],
    }
    ensemble = combine_forecasts(preds, weights={"rf": 0.75, "xgb": 0.25})
    assert ensemble.predictions == [99.0, 101.0, 103.0]
    assert ensemble.point_forecast == 103.0
    assert ensemble.ensemble_std == 2.0
