"""Additive seasonal decomposition, autoregressive Ridge forecaster, and ensemble combiner."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import Ridge


@dataclass(frozen=True, slots=True)
class SeasonalDecomposition:
    """Additive decomposition of a price series into trend, seasonal, and residual."""

    trend: list[float]
    seasonal: list[float]
    residual: list[float]
    period: int
    seasonal_strength: float


@dataclass(frozen=True, slots=True)
class SeasonalAutoregressiveForecast:
    """Output from the seasonal decomposition + Ridge AR forecaster."""

    model_name: str
    horizon_days: int
    predictions: list[float]
    point_forecast: float
    seasonal_strength: float
    trend_slope_per_day: float


@dataclass(frozen=True, slots=True)
class EnsembleForecast:
    """Weighted combination across multiple forecasting models."""

    predictions: list[float]
    point_forecast: float
    model_predictions: dict[str, list[float]]
    weights: dict[str, float]
    ensemble_std: float


def decompose_additive_series(
    prices: Sequence[float],
    *,
    period: int = 7,
) -> SeasonalDecomposition:
    """Decompose a price sequence into smooth trend, periodic seasonal, and residual."""
    arr = np.array([float(p) for p in prices], dtype=float)
    n = len(arr)
    if n < 3:
        return SeasonalDecomposition(
            trend=arr.tolist(),
            seasonal=[0.0] * n,
            residual=[0.0] * n,
            period=period,
            seasonal_strength=0.0,
        )

    eff_period = max(2, min(period, n))
    half = eff_period // 2
    trend = np.zeros(n, dtype=float)
    for i in range(n):
        start = max(0, i - half)
        end = min(n, i + half + 1)
        trend[i] = float(np.mean(arr[start:end]))

    detrended = arr - trend
    seasonal_pattern = np.zeros(eff_period, dtype=float)
    for slot in range(eff_period):
        slot_vals = detrended[slot::eff_period]
        seasonal_pattern[slot] = float(np.mean(slot_vals)) if len(slot_vals) > 0 else 0.0
    seasonal_pattern -= float(np.mean(seasonal_pattern))

    seasonal = np.array([seasonal_pattern[i % eff_period] for i in range(n)], dtype=float)
    residual = arr - trend - seasonal

    var_sr = float(np.var(seasonal + residual))
    var_r = float(np.var(residual))
    strength = max(0.0, min(1.0, 1.0 - (var_r / var_sr))) if var_sr > 1e-9 else 0.0

    return SeasonalDecomposition(
        trend=[round(float(x), 4) for x in trend],
        seasonal=[round(float(x), 4) for x in seasonal],
        residual=[round(float(x), 4) for x in residual],
        period=eff_period,
        seasonal_strength=round(strength, 4),
    )


class SeasonalAutoregressiveForecaster:
    """Forecasts deseasonalized prices via Ridge autoregression and re-applies seasonality."""

    def __init__(self, *, period: int = 7, lags: int = 4, alpha: float = 1.0) -> None:
        self.period = period
        self.lags = lags
        self.alpha = alpha
        self._model = Ridge(alpha=alpha)
        self._prices: list[float] = []
        self._decomp: SeasonalDecomposition | None = None
        self._slope: float = 0.0
        self._fitted = False

    def fit(self, prices: Sequence[float]) -> SeasonalAutoregressiveForecaster:
        """Fit Ridge AR model on deseasonalized price series."""
        series = [float(p) for p in prices if p > 0 and np.isfinite(p)]
        if len(series) < 6:
            raise ValueError("SeasonalAutoregressiveForecaster requires at least 6 points")

        self._prices = series
        self._decomp = decompose_additive_series(series, period=self.period)
        deseasonalized = np.array(series, dtype=float) - np.array(
            self._decomp.seasonal, dtype=float
        )

        x_idx = np.arange(len(deseasonalized), dtype=float)
        self._slope = float(np.polyfit(x_idx, deseasonalized, 1)[0])

        eff_lags = min(self.lags, len(deseasonalized) - 2)
        rows: list[list[float]] = []
        targets: list[float] = []
        for idx in range(eff_lags, len(deseasonalized)):
            lag_feats = [float(deseasonalized[idx - k]) for k in range(1, eff_lags + 1)]
            lag_feats.append(float(idx))
            rows.append(lag_feats)
            targets.append(float(deseasonalized[idx]))

        self._model.fit(np.array(rows, dtype=float), np.array(targets, dtype=float))
        self._fitted = True
        return self

    def predict(self, *, horizon_days: int = 14) -> SeasonalAutoregressiveForecast:
        """Project future prices by combining Ridge AR rollout and seasonal cycle."""
        if not self._fitted or self._decomp is None:
            raise RuntimeError("Model must be fitted before calling predict()")

        deseasonalized = [
            float(p) - s
            for p, s in zip(self._prices, self._decomp.seasonal, strict=True)
        ]
        eff_lags = min(self.lags, len(deseasonalized) - 2)
        cycle = self._decomp.seasonal[-self._decomp.period :]

        preds: list[float] = []
        base_len = len(deseasonalized)
        for step in range(horizon_days):
            idx = base_len + step
            lag_feats = [float(deseasonalized[-k]) for k in range(1, eff_lags + 1)]
            lag_feats.append(float(idx))
            next_deseas = float(self._model.predict(np.array([lag_feats], dtype=float))[0])
            deseasonalized.append(next_deseas)

            seasonal_adj = cycle[step % len(cycle)] if cycle else 0.0
            raw_pred = max(0.01, next_deseas + seasonal_adj)
            preds.append(round(raw_pred, 2))

        return SeasonalAutoregressiveForecast(
            model_name="seasonal_ar_ridge",
            horizon_days=horizon_days,
            predictions=preds,
            point_forecast=preds[-1],
            seasonal_strength=self._decomp.seasonal_strength,
            trend_slope_per_day=round(self._slope, 4),
        )


def combine_forecasts(
    model_predictions: dict[str, list[float]],
    *,
    weights: dict[str, float] | None = None,
) -> EnsembleForecast:
    """Combine equal-length forecast trajectories into a weighted ensemble forecast."""
    if not model_predictions:
        raise ValueError("model_predictions must not be empty")

    lengths = {len(v) for v in model_predictions.values()}
    if len(lengths) != 1:
        raise ValueError("All model prediction sequences must have equal length")
    horizon = next(iter(lengths))

    if weights is None:
        raw_weights = {name: 1.0 / len(model_predictions) for name in model_predictions}
    else:
        total = sum(max(0.0, weights.get(name, 0.0)) for name in model_predictions)
        if total <= 0:
            raw_weights = {name: 1.0 / len(model_predictions) for name in model_predictions}
        else:
            raw_weights = {
                name: max(0.0, weights.get(name, 0.0)) / total
                for name in model_predictions
            }

    combined: list[float] = []
    step_stds: list[float] = []
    for step in range(horizon):
        step_vals = [model_predictions[name][step] for name in model_predictions]
        weighted_val = sum(
            model_predictions[name][step] * raw_weights[name]
            for name in model_predictions
        )
        combined.append(round(max(0.01, weighted_val), 2))
        step_stds.append(float(np.std(step_vals)))

    return EnsembleForecast(
        predictions=combined,
        point_forecast=combined[-1],
        model_predictions=model_predictions,
        weights={k: round(v, 4) for k, v in raw_weights.items()},
        ensemble_std=round(float(np.mean(step_stds)) if step_stds else 0.0, 4),
    )
