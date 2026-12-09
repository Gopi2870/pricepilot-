"""Tests for Phase 16 PR #31: historical price data preparation."""

from datetime import UTC, datetime, timedelta

from pricepilot_ai.forecasting.data_prep import (
    clip_outliers,
    deduplicate_and_sort,
    prepare_price_history,
    resample_daily,
    temporal_train_val_split,
)
from pricepilot_ai.forecasting.forecaster import PricePoint


def test_deduplicate_and_sort_filters_invalid_and_keeps_latest_per_day() -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    history = [
        PricePoint(observed_at=base + timedelta(days=1, hours=18), price=195.0),
        PricePoint(observed_at=base + timedelta(days=1, hours=8), price=205.0),
        PricePoint(observed_at=base, price=210.0),
        PricePoint(observed_at=base + timedelta(days=2), price=-10.0),
    ]
    cleaned = deduplicate_and_sort(history)
    assert len(cleaned) == 2
    assert cleaned[0].price == 210.0
    assert cleaned[1].price == 195.0


def test_resample_daily_interpolates_missing_days() -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    points = [
        PricePoint(observed_at=base, price=100.0),
        PricePoint(observed_at=base + timedelta(days=4), price=140.0),
    ]
    resampled, filled_count = resample_daily(points, fill_method="linear")
    assert len(resampled) == 5
    assert filled_count == 3
    assert [p.price for p in resampled] == [100.0, 110.0, 120.0, 130.0, 140.0]


def test_clip_outliers_caps_extreme_spike_and_prepare_reports_diagnostics() -> None:
    base = datetime(2026, 1, 1, tzinfo=UTC)
    history = [
        PricePoint(observed_at=base + timedelta(days=i), price=100.0 + (i % 3))
        for i in range(15)
    ]
    # Inject a 10x typo spike on day 7
    history[7] = PricePoint(observed_at=base + timedelta(days=7), price=1500.0)

    clipped, count = clip_outliers(history)
    assert count == 1
    assert clipped[7].price < 110.0

    prepared = prepare_price_history(history, min_points_for_ml=14)
    assert prepared.quality.is_sufficient_for_ml is True
    assert prepared.quality.outliers_clipped == 1
    assert prepared.quality.clean_count == 15

    split = temporal_train_val_split(prepared.points, val_ratio=0.2, min_val_points=3)
    assert len(split.train) == 12
    assert len(split.validation) == 3
    assert split.train[-1].observed_at < split.validation[0].observed_at
