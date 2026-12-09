"""Baseline time-series forecasting models for price benchmarking."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True, slots=True)
class BaselineForecast:
    """Output of a classical statistical baseline forecaster."""

    model_name: str
    horizon_days: int
    predictions: list[float]
    point_forecast: float
    residual_std: float


def _safe_prices(prices: Sequence[float]) -> list[float]:
    cleaned = [float(p) for p in prices if p > 0 and np.isfinite(p)]
    if not cleaned:
        raise ValueError("prices must contain at least one positive finite value")
    return cleaned


def naive_last_forecast(
    prices: Sequence[float],
    *,
    horizon_days: int = 14,
) -> BaselineForecast:
    """Forecast future prices as equal to the most recent observed price."""
    series = _safe_prices(prices)
    last_price = round(series[-1], 2)
    residuals = np.diff(series) if len(series) > 1 else np.array([0.0])
    preds = [last_price for _ in range(horizon_days)]
    return BaselineForecast(
        model_name="naive_last",
        horizon_days=horizon_days,
        predictions=preds,
        point_forecast=last_price,
        residual_std=round(float(np.std(residuals)), 4),
    )


def moving_average_forecast(
    prices: Sequence[float],
    *,
    window: int = 7,
    horizon_days: int = 14,
) -> BaselineForecast:
    """Forecast future prices using the trailing simple moving average."""
    series = _safe_prices(prices)
    w = max(1, min(window, len(series)))
    mean_val = round(float(np.mean(series[-w:])), 2)

    fitted: list[float] = []
    for idx in range(1, len(series)):
        start = max(0, idx - w)
        fitted.append(float(np.mean(series[start:idx])))
    residuals = (
        np.array(series[1:]) - np.array(fitted) if fitted else np.array([0.0])
    )
    preds = [mean_val for _ in range(horizon_days)]
    return BaselineForecast(
        model_name=f"moving_average_{w}",
        horizon_days=horizon_days,
        predictions=preds,
        point_forecast=mean_val,
        residual_std=round(float(np.std(residuals)), 4),
    )


def seasonal_naive_forecast(
    prices: Sequence[float],
    *,
    season_length: int = 7,
    horizon_days: int = 14,
) -> BaselineForecast:
    """Forecast by repeating the most recent seasonal cycle (e.g. weekly)."""
    series = _safe_prices(prices)
    cycle = series[-season_length:] if len(series) >= season_length else series
    preds = [round(cycle[step % len(cycle)], 2) for step in range(horizon_days)]

    if len(series) > season_length:
        residuals = np.array(series[season_length:]) - np.array(series[:-season_length])
        res_std = float(np.std(residuals))
    else:
        res_std = float(np.std(np.diff(series))) if len(series) > 1 else 0.0

    return BaselineForecast(
        model_name=f"seasonal_naive_{season_length}",
        horizon_days=horizon_days,
        predictions=preds,
        point_forecast=preds[-1],
        residual_std=round(res_std, 4),
    )


def holt_linear_forecast(
    prices: Sequence[float],
    *,
    alpha: float = 0.35,
    beta: float = 0.15,
    damping: float = 0.9,
    horizon_days: int = 14,
) -> BaselineForecast:
    """Damped Holt linear trend exponential smoothing forecaster."""
    series = _safe_prices(prices)
    if len(series) == 1:
        val = round(series[0], 2)
        return BaselineForecast(
            model_name="holt_linear_damped",
            horizon_days=horizon_days,
            predictions=[val for _ in range(horizon_days)],
            point_forecast=val,
            residual_std=0.0,
        )

    level = series[0]
    trend = series[1] - series[0]
    residuals: list[float] = []

    for actual in series[1:]:
        forecast_step = level + damping * trend
        residuals.append(actual - forecast_step)
        prev_level = level
        level = alpha * actual + (1.0 - alpha) * forecast_step
        trend = beta * (level - prev_level) + (1.0 - beta) * damping * trend

    preds: list[float] = []
    cumulative_damp = 0.0
    for step in range(1, horizon_days + 1):
        cumulative_damp += damping**step
        raw_pred = max(0.01, level + cumulative_damp * trend)
        preds.append(round(raw_pred, 2))

    return BaselineForecast(
        model_name="holt_linear_damped",
        horizon_days=horizon_days,
        predictions=preds,
        point_forecast=preds[-1],
        residual_std=round(float(np.std(residuals)) if residuals else 0.0, 4),
    )


def run_all_baselines(
    prices: Sequence[float],
    *,
    horizon_days: int = 14,
) -> dict[str, BaselineForecast]:
    """Execute all baseline forecasters on a price series."""
    results = [
        naive_last_forecast(prices, horizon_days=horizon_days),
        moving_average_forecast(prices, window=7, horizon_days=horizon_days),
        seasonal_naive_forecast(prices, season_length=7, horizon_days=horizon_days),
        holt_linear_forecast(prices, horizon_days=horizon_days),
    ]
    return {item.model_name: item for item in results}
