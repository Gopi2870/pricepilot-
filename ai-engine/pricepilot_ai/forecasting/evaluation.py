"""Walk-forward backtesting and error metrics for forecasting models."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from pricepilot_ai.forecasting.baselines import holt_linear_forecast
from pricepilot_ai.forecasting.forecaster import PricePoint
from pricepilot_ai.forecasting.rf_model import RandomForestPriceForecaster
from pricepilot_ai.forecasting.timeseries_model import SeasonalAutoregressiveForecaster
from pricepilot_ai.forecasting.xgb_model import GradientBoostedPriceForecaster


@dataclass(frozen=True, slots=True)
class RegressionMetrics:
    """Standard forecasting accuracy and directional metrics."""

    mae: float
    rmse: float
    mape: float
    smape: float
    directional_accuracy: float
    sample_count: int


@dataclass(frozen=True, slots=True)
class ModelLeaderboardEntry:
    """Evaluated model performance across backtest folds."""

    model_name: str
    metrics: RegressionMetrics
    folds_evaluated: int


@dataclass(frozen=True, slots=True)
class BacktestReport:
    """Ranked comparison of forecasting models on historical windows."""

    winner_model: str
    leaderboard: list[ModelLeaderboardEntry]
    horizon_days: int


def compute_regression_metrics(
    actuals: Sequence[float],
    predictions: Sequence[float],
    *,
    previous_actuals: Sequence[float] | None = None,
) -> RegressionMetrics:
    """Compute MAE, RMSE, MAPE, sMAPE, and directional accuracy."""
    if len(actuals) != len(predictions) or not actuals:
        raise ValueError("actuals and predictions must be non-empty and equal length")

    act = np.array(actuals, dtype=float)
    pred = np.array(predictions, dtype=float)
    errors = np.abs(act - pred)

    mae = float(np.mean(errors))
    rmse = float(np.sqrt(np.mean((act - pred) ** 2)))

    non_zero = np.where(np.abs(act) > 1e-9, np.abs(act), 1.0)
    mape = float(np.mean(errors / non_zero) * 100.0)

    denom = np.where((np.abs(act) + np.abs(pred)) > 1e-9, np.abs(act) + np.abs(pred), 1.0)
    smape = float(np.mean(2.0 * errors / denom) * 100.0)

    if previous_actuals is not None and len(previous_actuals) == len(actuals):
        prev = np.array(previous_actuals, dtype=float)
        actual_dir = np.sign(act - prev)
        pred_dir = np.sign(pred - prev)
        dir_acc = float(np.mean(actual_dir == pred_dir))
    elif len(act) > 1:
        actual_dir = np.sign(np.diff(act))
        pred_dir = np.sign(np.diff(pred))
        dir_acc = float(np.mean(actual_dir == pred_dir))
    else:
        dir_acc = 1.0

    return RegressionMetrics(
        mae=round(mae, 4),
        rmse=round(rmse, 4),
        mape=round(mape, 4),
        smape=round(smape, 4),
        directional_accuracy=round(dir_acc, 4),
        sample_count=len(actuals),
    )


def _eval_holt(train: Sequence[PricePoint], horizon: int) -> list[float]:
    return holt_linear_forecast(
        [p.price for p in train], horizon_days=horizon
    ).predictions


def _eval_rf(train: Sequence[PricePoint], horizon: int) -> list[float]:
    model = RandomForestPriceForecaster(n_estimators=30, max_depth=5)
    model.fit(train)
    return model.predict(horizon_days=horizon).predictions


def _eval_gb(train: Sequence[PricePoint], horizon: int) -> list[float]:
    model = GradientBoostedPriceForecaster(n_estimators=30, max_depth=3)
    model.fit(train)
    return model.predict(horizon_days=horizon).predictions


def _eval_seasonal_ar(train: Sequence[PricePoint], horizon: int) -> list[float]:
    model = SeasonalAutoregressiveForecaster(period=7, lags=4)
    model.fit([p.price for p in train])
    return model.predict(horizon_days=horizon).predictions


def walk_forward_backtest(
    points: Sequence[PricePoint],
    *,
    horizon_days: int = 7,
    min_train_size: int = 14,
    step_size: int = 3,
) -> BacktestReport:
    """Run expanding-window walk-forward evaluation across candidate forecasters."""
    ordered = sorted(points, key=lambda p: p.observed_at)
    if len(ordered) < min_train_size + horizon_days:
        raise ValueError(
            "Insufficient points for walk-forward backtest: "
            f"need at least {min_train_size + horizon_days}, got {len(ordered)}"
        )

    candidates: dict[str, Callable[[Sequence[PricePoint], int], list[float]]] = {
        "holt_linear_damped": _eval_holt,
        "random_forest": _eval_rf,
        "gradient_boosted": _eval_gb,
        "seasonal_ar_ridge": _eval_seasonal_ar,
    }

    collected_actuals: dict[str, list[float]] = {name: [] for name in candidates}
    collected_preds: dict[str, list[float]] = {name: [] for name in candidates}
    collected_prevs: dict[str, list[float]] = {name: [] for name in candidates}
    fold_counts: dict[str, int] = {name: 0 for name in candidates}

    max_cutoff = len(ordered) - horizon_days
    for cutoff in range(min_train_size, max_cutoff + 1, max(1, step_size)):
        train_slice = ordered[:cutoff]
        test_slice = ordered[cutoff : cutoff + horizon_days]
        anchor_price = float(train_slice[-1].price)
        actual_vals = [float(p.price) for p in test_slice]

        for name, runner in candidates.items():
            preds = runner(train_slice, horizon_days)
            collected_actuals[name].extend(actual_vals)
            collected_preds[name].extend(preds[: len(actual_vals)])
            collected_prevs[name].extend([anchor_price] * len(actual_vals))
            fold_counts[name] += 1

    leaderboard: list[ModelLeaderboardEntry] = []
    for name in candidates:
        metrics = compute_regression_metrics(
            collected_actuals[name],
            collected_preds[name],
            previous_actuals=collected_prevs[name],
        )
        leaderboard.append(
            ModelLeaderboardEntry(
                model_name=name,
                metrics=metrics,
                folds_evaluated=fold_counts[name],
            )
        )

    leaderboard.sort(key=lambda entry: (entry.metrics.rmse, entry.metrics.mae))
    winner = leaderboard[0].model_name
    return BacktestReport(
        winner_model=winner,
        leaderboard=leaderboard,
        horizon_days=horizon_days,
    )
