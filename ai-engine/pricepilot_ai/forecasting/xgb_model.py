"""Gradient-boosted (XGBoost / sklearn GBT) price forecaster with quantile bands."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

from pricepilot_ai.forecasting.features import (
    FEATURE_NAMES,
    build_feature_matrix,
    build_single_feature_vector,
)
from pricepilot_ai.forecasting.forecaster import PricePoint

try:
    from xgboost import XGBRegressor  # type: ignore[import-not-found]

    HAS_XGBOOST = True
except ImportError:  # pragma: no cover - fallback tested when xgboost absent
    XGBRegressor = None
    HAS_XGBOOST = False


@dataclass(frozen=True, slots=True)
class BoostedForecast:
    """Output from the gradient-boosted price forecasting model."""

    model_name: str
    backend_used: str
    horizon_days: int
    predictions: list[float]
    point_forecast: float
    lower_band: list[float]
    upper_band: list[float]
    feature_importances: dict[str, float]
    training_samples: int


class GradientBoostedPriceForecaster:
    """Trainable XGBoost/GradientBoosting forecaster with quantile interval estimators."""

    def __init__(
        self,
        *,
        n_estimators: int = 80,
        max_depth: int = 3,
        learning_rate: float = 0.08,
        prefer_xgboost: bool = True,
        random_state: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.prefer_xgboost = prefer_xgboost
        self.random_state = random_state

        self._use_xgb = prefer_xgboost and HAS_XGBOOST and XGBRegressor is not None
        self._backend_used = "xgboost" if self._use_xgb else "sklearn_gbr"
        self._point_model: Any = self._build_point_model()
        self._lower_model = GradientBoostingRegressor(
            loss="quantile",
            alpha=0.10,
            n_estimators=max(20, n_estimators // 2),
            max_depth=max(2, max_depth),
            learning_rate=learning_rate,
            random_state=random_state,
        )
        self._upper_model = GradientBoostingRegressor(
            loss="quantile",
            alpha=0.90,
            n_estimators=max(20, n_estimators // 2),
            max_depth=max(2, max_depth),
            learning_rate=learning_rate,
            random_state=random_state,
        )
        self._history: list[PricePoint] = []
        self._training_samples: int = 0
        self._fitted: bool = False

    def _build_point_model(self) -> Any:
        if self._use_xgb and XGBRegressor is not None:
            return XGBRegressor(
                n_estimators=self.n_estimators,
                max_depth=self.max_depth,
                learning_rate=self.learning_rate,
                subsample=0.9,
                colsample_bytree=0.9,
                random_state=self.random_state,
                verbosity=0,
            )
        return GradientBoostingRegressor(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            learning_rate=self.learning_rate,
            subsample=0.9,
            random_state=self.random_state,
        )

    def fit(self, points: Sequence[PricePoint]) -> GradientBoostedPriceForecaster:
        """Fit point and quantile gradient-boosted regressors on historical prices."""
        ordered = sorted(points, key=lambda p: p.observed_at)
        if len(ordered) < 4:
            raise ValueError("GradientBoostedPriceForecaster requires at least 4 points")

        matrix = build_feature_matrix(ordered)
        self._point_model.fit(matrix.X, matrix.y)
        self._lower_model.fit(matrix.X, matrix.y)
        self._upper_model.fit(matrix.X, matrix.y)
        self._history = list(ordered)
        self._training_samples = len(matrix.y)
        self._fitted = True
        return self

    def feature_importances(self) -> dict[str, float]:
        """Return rounded feature importances keyed by FEATURE_NAMES."""
        if not self._fitted:
            return {}
        raw = self._point_model.feature_importances_
        return {
            name: round(float(score), 4)
            for name, score in zip(FEATURE_NAMES, raw, strict=True)
        }

    def predict(self, *, horizon_days: int = 14) -> BoostedForecast:
        """Run recursive multi-step predictions with 10th/90th quantile bands."""
        if not self._fitted or not self._history:
            raise RuntimeError("Model must be fitted before calling predict()")

        roll_prices = [float(p.price) for p in self._history]
        current_dt = self._history[-1].observed_at
        predictions: list[float] = []
        lower_band: list[float] = []
        upper_band: list[float] = []

        for _step in range(horizon_days):
            current_dt = current_dt + timedelta(days=1)
            row = np.array(
                [build_single_feature_vector(len(roll_prices), current_dt, roll_prices)],
                dtype=float,
            )
            point = max(0.01, float(self._point_model.predict(row)[0]))
            low = max(0.01, float(self._lower_model.predict(row)[0]))
            high = max(0.01, float(self._upper_model.predict(row)[0]))

            low_ordered = min(low, point)
            high_ordered = max(high, point)

            roll_prices.append(point)
            predictions.append(round(point, 2))
            lower_band.append(round(low_ordered, 2))
            upper_band.append(round(high_ordered, 2))

        return BoostedForecast(
            model_name="gradient_boosted",
            backend_used=self._backend_used,
            horizon_days=horizon_days,
            predictions=predictions,
            point_forecast=predictions[-1],
            lower_band=lower_band,
            upper_band=upper_band,
            feature_importances=self.feature_importances(),
            training_samples=self._training_samples,
        )


def forecast_with_gradient_boosting(
    points: Sequence[PricePoint],
    *,
    horizon_days: int = 14,
    n_estimators: int = 80,
    max_depth: int = 3,
    learning_rate: float = 0.08,
) -> BoostedForecast:
    """Fit and forecast with gradient boosting in one call."""
    model = GradientBoostedPriceForecaster(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
    )
    model.fit(points)
    return model.predict(horizon_days=horizon_days)
