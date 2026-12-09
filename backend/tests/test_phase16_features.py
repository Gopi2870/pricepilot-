"""Tests for Phase 16 PR #32: time-series feature engineering."""

from datetime import UTC, datetime, timedelta

import numpy as np
from pricepilot_ai.forecasting.features import (
    FEATURE_NAMES,
    build_feature_matrix,
    build_single_feature_vector,
    compute_ema,
    is_retail_holiday_window,
)
from pricepilot_ai.forecasting.forecaster import PricePoint


def test_build_feature_matrix_shapes_and_no_nans() -> None:
    base = datetime(2026, 11, 15, tzinfo=UTC)
    points = [
        PricePoint(observed_at=base + timedelta(days=i), price=300.0 - i * 1.5)
        for i in range(20)
    ]
    matrix = build_feature_matrix(points)
    assert matrix.X.shape == (19, len(FEATURE_NAMES))
    assert matrix.y.shape == (19,)
    assert not np.isnan(matrix.X).any()
    assert not np.isnan(matrix.y).any()


def test_build_single_feature_vector_lags_and_cyclical_bounds() -> None:
    prices = [100.0 + i for i in range(15)]
    dt = datetime(2026, 11, 27, tzinfo=UTC)  # Black Friday window
    vec = build_single_feature_vector(15, dt, prices)
    feature_map = dict(zip(FEATURE_NAMES, vec, strict=True))

    assert feature_map["lag_1"] == 114.0
    assert feature_map["lag_7"] == 108.0
    assert feature_map["rolling_min_14"] == 101.0
    assert feature_map["rolling_max_14"] == 114.0
    assert -1.0 <= feature_map["dow_sin"] <= 1.0
    assert -1.0 <= feature_map["month_cos"] <= 1.0
    assert feature_map["is_holiday_season"] == 1.0
    assert is_retail_holiday_window(datetime(2026, 3, 10, tzinfo=UTC)) == 0.0
    assert compute_ema([100.0, 110.0, 120.0], span=3) > 100.0
