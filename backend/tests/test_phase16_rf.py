"""Tests for Phase 16 PR #34: Random Forest price forecaster."""

from datetime import UTC, datetime, timedelta

from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.forecasting.rf_model import (
    RandomForestPriceForecaster,
    forecast_with_random_forest,
)


def test_random_forest_forecaster_outputs_predictions_and_importances() -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    points = [
        PricePoint(
            observed_at=base + timedelta(days=i),
            price=250.0 - i * 0.8 + (3.0 if i % 7 == 0 else 0.0),
        )
        for i in range(30)
    ]

    result = forecast_with_random_forest(points, horizon_days=10, n_estimators=30)
    assert result.model_name == "random_forest"
    assert len(result.predictions) == 10
    assert result.point_forecast == result.predictions[-1]
    assert result.tree_std >= 0.0
    assert result.training_samples == 29
    assert abs(sum(result.feature_importances.values()) - 1.0) < 0.02


def test_random_forest_requires_fit_before_predict() -> None:
    model = RandomForestPriceForecaster(n_estimators=20)
    try:
        model.predict(horizon_days=5)
        raised = False
    except RuntimeError:
        raised = True
    assert raised is True
