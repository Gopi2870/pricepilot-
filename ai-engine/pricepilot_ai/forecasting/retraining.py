"""Automated model retraining, champion/challenger evaluation, and versioning."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from pricepilot_ai.forecasting.baselines import holt_linear_forecast
from pricepilot_ai.forecasting.confidence import calibrate_confidence_and_advice
from pricepilot_ai.forecasting.data_prep import prepare_price_history
from pricepilot_ai.forecasting.evaluation import walk_forward_backtest
from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.forecasting.rf_model import forecast_with_random_forest
from pricepilot_ai.forecasting.timeseries_model import (
    SeasonalAutoregressiveForecaster,
    combine_forecasts,
)
from pricepilot_ai.forecasting.xgb_model import forecast_with_gradient_boosting


@dataclass(frozen=True, slots=True)
class RetrainingOutcome:
    """Result of an end-to-end model retraining and forecast generation run."""

    version: str
    algorithm: str
    metrics: dict[str, float]
    promoted: bool
    trained_at: datetime
    samples_used: int
    horizon_days: int
    forecast_predictions: list[float]
    confidence_score: float
    lower_bound: Decimal
    upper_bound: Decimal
    recommendation_action: str
    explanation: str


def run_retraining_pipeline(
    history: Sequence[PricePoint],
    *,
    horizon_days: int = 14,
    previous_best_rmse: float | None = None,
    version_tag: str | None = None,
) -> RetrainingOutcome:
    """Prepare history, benchmark models, fit ensemble, and decide promotion."""
    now = datetime.now(UTC)
    version = version_tag or now.strftime("v%Y.%m.%d.%H%M%S")
    prepared = prepare_price_history(history, min_points_for_ml=14)
    points = prepared.points

    if not points:
        raise ValueError("Cannot run retraining pipeline without valid price history")

    current_price = points[-1].price

    if len(points) >= 18:
        eval_horizon = min(7, max(3, horizon_days // 2))
        backtest = walk_forward_backtest(
            points,
            horizon_days=eval_horizon,
            min_train_size=12,
            step_size=2,
        )
        winner = backtest.leaderboard[0]
        metrics_dict = {
            "mae": winner.metrics.mae,
            "rmse": winner.metrics.rmse,
            "mape": winner.metrics.mape,
            "smape": winner.metrics.smape,
            "directional_accuracy": winner.metrics.directional_accuracy,
        }
        champion_rmse = winner.metrics.rmse
        algorithm = f"ensemble_champion_{winner.model_name}"

        rf_out = forecast_with_random_forest(points, horizon_days=horizon_days)
        gb_out = forecast_with_gradient_boosting(points, horizon_days=horizon_days)
        sar = SeasonalAutoregressiveForecaster(period=7, lags=4)
        sar.fit([p.price for p in points])
        sar_out = sar.predict(horizon_days=horizon_days)

        weights = {
            "random_forest": 0.35,
            "gradient_boosted": 0.40,
            "seasonal_ar_ridge": 0.25,
        }
        if winner.model_name in weights:
            weights[winner.model_name] += 0.25

        ensemble = combine_forecasts(
            {
                "random_forest": rf_out.predictions,
                "gradient_boosted": gb_out.predictions,
                "seasonal_ar_ridge": sar_out.predictions,
            },
            weights=weights,
        )
        preds = ensemble.predictions
        ensemble_std = ensemble.ensemble_std
        residual_mae = winner.metrics.mae
    else:
        holt = holt_linear_forecast(
            [p.price for p in points], horizon_days=horizon_days
        )
        preds = holt.predictions
        ensemble_std = holt.residual_std
        residual_mae = holt.residual_std
        champion_rmse = holt.residual_std
        algorithm = "holt_linear_damped_fallback"
        metrics_dict = {
            "mae": round(holt.residual_std, 4),
            "rmse": round(holt.residual_std, 4),
            "mape": 0.0,
            "smape": 0.0,
            "directional_accuracy": 0.5,
        }

    promoted = previous_best_rmse is None or champion_rmse <= previous_best_rmse * 1.02
    assessment = calibrate_confidence_and_advice(
        current_price=current_price,
        predicted_price=preds[-1],
        horizon_days=horizon_days,
        history_count=len(points),
        ensemble_std=ensemble_std,
        residual_mae=residual_mae,
        coverage_ratio=prepared.quality.coverage_ratio,
    )

    return RetrainingOutcome(
        version=version,
        algorithm=algorithm,
        metrics=metrics_dict,
        promoted=promoted,
        trained_at=now,
        samples_used=len(points),
        horizon_days=horizon_days,
        forecast_predictions=preds,
        confidence_score=assessment.confidence_score,
        lower_bound=assessment.lower_bound,
        upper_bound=assessment.upper_bound,
        recommendation_action=assessment.recommendation_action,
        explanation=assessment.explanation,
    )
