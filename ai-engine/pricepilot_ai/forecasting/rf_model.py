"""Random Forest multi-step price forecaster with tree-spread uncertainty."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta

import numpy as np
from sklearn.ensemble import RandomForestRegressor

from pricepilot_ai.forecasting.features import (
    FEATURE_NAMES,
    build_feature_matrix,
    build_single_feature_vector,
)
from pricepilot_ai.forecasting.forecaster import PricePoint


@dataclass(frozen=True, slots=True)
class RandomForestForecast:
    """Output from the Random Forest price forecasting model."""

    model_name: str
    horizon_days: int
    predictions: list[float]
    point_forecast: float
    tree_std: float
    feature_importances: dict[str, float]
    training_samples: int


class RandomForestPriceForecaster:
    """Trainable Random Forest price forecaster with recursive rollout."""

    def __init__(
        self,
        *,
        n_estimators: int = 80,
        max_depth: int | None = 6,
        min_samples_leaf: int = 2,
        random_state: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.random_state = random_state
        self._model = RandomForestRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            min_samples_leaf=min_samples_leaf,
            random_state=random_state,
        )
        self._history: list[PricePoint] = []
        self._training_samples: int = 0
        self._fitted: bool = False

    def fit(self, points: Sequence[PricePoint]) -> RandomForestPriceForecaster:
        """Fit the Random Forest regressor on chronological price points."""
        ordered = sorted(points, key=lambda p: p.observed_at)
        if len(ordered) < 4:
            raise ValueError("RandomForestPriceForecaster requires at least 4 price points")

        matrix = build_feature_matrix(ordered)
        self._model.fit(matrix.X, matrix.y)
        self._history = list(ordered)
        self._training_samples = len(matrix.y)
        self._fitted = True
        return self

    def feature_importances(self) -> dict[str, float]:
        """Return rounded feature importance mapping keyed by FEATURE_NAMES."""
        if not self._fitted:
            return {}
        raw = self._model.feature_importances_
        return {
            name: round(float(score), 4)
            for name, score in zip(FEATURE_NAMES, raw, strict=True)
        }

    def predict(self, *, horizon_days: int = 14) -> RandomForestForecast:
        """Generate recursive multi-day predictions and tree-ensemble std."""
        if not self._fitted or not self._history:
            raise RuntimeError("Model must be fitted before calling predict()")

        roll_prices = [float(p.price) for p in self._history]
        current_dt = self._history[-1].observed_at
        predictions: list[float] = []
        last_tree_std = 0.0

        for _step in range(horizon_days):
            current_dt = current_dt + timedelta(days=1)
            row = np.array(
                [build_single_feature_vector(len(roll_prices), current_dt, roll_prices)],
                dtype=float,
            )
            tree_preds = np.array(
                [float(est.predict(row)[0]) for est in self._model.estimators_],
                dtype=float,
            )
            pred = max(0.01, float(np.mean(tree_preds)))
            last_tree_std = float(np.std(tree_preds))
            roll_prices.append(pred)
            predictions.append(round(pred, 2))

        return RandomForestForecast(
            model_name="random_forest",
            horizon_days=horizon_days,
            predictions=predictions,
            point_forecast=predictions[-1],
            tree_std=round(last_tree_std, 4),
            feature_importances=self.feature_importances(),
            training_samples=self._training_samples,
        )


def forecast_with_random_forest(
    points: Sequence[PricePoint],
    *,
    horizon_days: int = 14,
    n_estimators: int = 80,
    max_depth: int | None = 6,
) -> RandomForestForecast:
    """Fit and forecast in one call."""
    model = RandomForestPriceForecaster(
        n_estimators=n_estimators,
        max_depth=max_depth,
    )
    model.fit(points)
    return model.predict(horizon_days=horizon_days)
