"""Tests for Phase 16 PR #35: Gradient Boosted / XGBoost price forecaster."""

from datetime import UTC, datetime, timedelta

from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.forecasting.xgb_model import (
    GradientBoostedPriceForecaster,
    forecast_with_gradient_boosting,
)


def test_gradient_boosted_forecaster_produces_ordered_quantile_bands() -> None:
    base = datetime(2026, 2, 1, tzinfo=UTC)
    points = [
        PricePoint(
            observed_at=base + timedelta(days=i),
            price=400.0 - i * 1.2 + (5.0 if i % 5 == 0 else -2.0),
        )
        for i in range(30)
    ]

    result = forecast_with_gradient_boosting(points, horizon_days=7, n_estimators=40)
    assert result.model_name == "gradient_boosted"
    assert result.backend_used in {"xgboost", "sklearn_gbr"}
    assert len(result.predictions) == 7
    assert len(result.lower_band) == 7
    assert len(result.upper_band) == 7
    for low, mid, high in zip(
        result.lower_band, result.predictions, result.upper_band, strict=True
    ):
        assert low <= mid <= high
    assert abs(sum(result.feature_importances.values()) - 1.0) < 0.02


def test_gradient_boosted_requires_minimum_history() -> None:
    base = datetime(2026, 2, 1, tzinfo=UTC)
    model = GradientBoostedPriceForecaster()
    try:
        model.fit([PricePoint(observed_at=base, price=100.0)])
        raised = False
    except ValueError:
        raised = True
    assert raised is True
