"""Time-series feature engineering for price forecasting models."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import numpy as np

from pricepilot_ai.forecasting.forecaster import PricePoint

FEATURE_NAMES: tuple[str, ...] = (
    "time_index",
    "lag_1",
    "lag_3",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_std_7",
    "rolling_min_14",
    "rolling_max_14",
    "ema_7",
    "momentum_7",
    "pct_from_rolling_mean",
    "dow_sin",
    "dow_cos",
    "month_sin",
    "month_cos",
    "is_weekend",
    "is_holiday_season",
)


@dataclass(frozen=True, slots=True)
class FeatureMatrix:
    """Engineered supervised learning matrix and aligned target prices."""

    X: np.ndarray
    y: np.ndarray
    feature_names: tuple[str, ...]
    dates: list[datetime]


def compute_ema(values: Sequence[float], span: int = 7) -> float:
    """Compute exponential moving average for a non-empty price sequence."""
    if not values:
        return 0.0
    alpha = 2.0 / (span + 1.0)
    ema = float(values[0])
    for val in values[1:]:
        ema = alpha * float(val) + (1.0 - alpha) * ema
    return ema


def is_retail_holiday_window(dt: datetime) -> float:
    """Return 1.0 during major retail promotional windows, else 0.0."""
    month = dt.month
    day = dt.day
    if month == 11 and day >= 20:
        return 1.0
    if month == 12 and day <= 26:
        return 1.0
    if month == 7 and 8 <= day <= 18:
        return 1.0
    if month == 5 and day >= 22:
        return 1.0
    return 0.0


def _lag_value(prices: Sequence[float], index: int, lag: int) -> float:
    pos = max(0, index - lag)
    return float(prices[pos])


def build_single_feature_vector(
    index: int,
    observed_at: datetime,
    prices: Sequence[float],
) -> list[float]:
    """Construct lag, rolling-window, momentum, and cyclical calendar features at index."""
    if not prices:
        raise ValueError("prices must contain at least one observation")

    safe_idx = min(max(index, 1), len(prices))
    history_slice = prices[:safe_idx]

    lag_1 = _lag_value(prices, safe_idx, 1)
    lag_3 = _lag_value(prices, safe_idx, 3)
    lag_7 = _lag_value(prices, safe_idx, 7)
    lag_14 = _lag_value(prices, safe_idx, 14)

    win_7 = history_slice[max(0, len(history_slice) - 7) :]
    win_14 = history_slice[max(0, len(history_slice) - 14) :]

    rolling_mean_7 = float(np.mean(win_7))
    rolling_std_7 = float(np.std(win_7))
    rolling_min_14 = float(np.min(win_14))
    rolling_max_14 = float(np.max(win_14))
    ema_7 = compute_ema(win_14, span=7)

    momentum_7 = (lag_1 - lag_7) / lag_7 if lag_7 > 0 else 0.0
    pct_from_mean = (lag_1 - rolling_mean_7) / rolling_mean_7 if rolling_mean_7 > 0 else 0.0

    dow_angle = 2.0 * math.pi * observed_at.weekday() / 7.0
    month_angle = 2.0 * math.pi * (observed_at.month - 1) / 12.0
    is_weekend = 1.0 if observed_at.weekday() >= 5 else 0.0
    holiday = is_retail_holiday_window(observed_at)

    return [
        float(index),
        lag_1,
        lag_3,
        lag_7,
        lag_14,
        rolling_mean_7,
        rolling_std_7,
        rolling_min_14,
        rolling_max_14,
        ema_7,
        momentum_7,
        pct_from_mean,
        math.sin(dow_angle),
        math.cos(dow_angle),
        math.sin(month_angle),
        math.cos(month_angle),
        is_weekend,
        holiday,
    ]


def build_feature_matrix(
    points: Sequence[PricePoint],
    *,
    start_index: int = 1,
) -> FeatureMatrix:
    """Build supervised feature matrix X and target vector y from ordered PricePoints."""
    ordered = sorted(points, key=lambda p: p.observed_at)
    if len(ordered) <= start_index:
        return FeatureMatrix(
            X=np.empty((0, len(FEATURE_NAMES)), dtype=float),
            y=np.empty((0,), dtype=float),
            feature_names=FEATURE_NAMES,
            dates=[],
        )

    prices = [float(p.price) for p in ordered]
    rows: list[list[float]] = []
    targets: list[float] = []
    dates: list[datetime] = []

    for idx in range(start_index, len(ordered)):
        rows.append(build_single_feature_vector(idx, ordered[idx].observed_at, prices))
        targets.append(prices[idx])
        dates.append(ordered[idx].observed_at)

    return FeatureMatrix(
        X=np.array(rows, dtype=float),
        y=np.array(targets, dtype=float),
        feature_names=FEATURE_NAMES,
        dates=dates,
    )
