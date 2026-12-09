"""Historical price data preparation, resampling, outlier clipping, and diagnostics."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta

import numpy as np

from pricepilot_ai.forecasting.forecaster import PricePoint


@dataclass(frozen=True, slots=True)
class DataQualityReport:
    """Diagnostic summary of a prepared price time series."""

    raw_count: int
    clean_count: int
    missing_days_filled: int
    outliers_clipped: int
    span_days: int
    coverage_ratio: float
    is_sufficient_for_ml: bool
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class PreparedTimeSeries:
    """Cleaned, daily-resampled price series alongside quality metadata."""

    points: list[PricePoint]
    quality: DataQualityReport


@dataclass(frozen=True, slots=True)
class TemporalSplit:
    """Chronological train/validation split without lookahead leakage."""

    train: list[PricePoint]
    validation: list[PricePoint]


def _normalize_utc_date(dt: datetime) -> date:
    if dt.tzinfo is None:
        return dt.date()
    return dt.astimezone(UTC).date()


def deduplicate_and_sort(
    history: Sequence[PricePoint],
    *,
    aggregation: str = "last",
) -> list[PricePoint]:
    """Filter non-positive prices, sort chronologically, and collapse same-day points."""
    valid = [p for p in history if p.price > 0 and np.isfinite(p.price)]
    if not valid:
        return []

    by_day: dict[date, list[PricePoint]] = defaultdict(list)
    for point in sorted(valid, key=lambda p: p.observed_at):
        by_day[_normalize_utc_date(point.observed_at)].append(point)

    collapsed: list[PricePoint] = []
    for day in sorted(by_day):
        day_points = by_day[day]
        if aggregation == "mean":
            price = float(np.mean([p.price for p in day_points]))
        else:
            price = float(day_points[-1].price)
        collapsed.append(
            PricePoint(
                observed_at=datetime.combine(day, time(0, 0), tzinfo=UTC),
                price=round(price, 2),
            )
        )
    return collapsed


def resample_daily(
    points: Sequence[PricePoint],
    *,
    fill_method: str = "linear",
) -> tuple[list[PricePoint], int]:
    """Resample daily points onto a continuous calendar grid, filling missing days."""
    if not points:
        return [], 0
    if len(points) == 1:
        return [points[0]], 0

    ordered = sorted(points, key=lambda p: p.observed_at)
    start_day = _normalize_utc_date(ordered[0].observed_at)
    end_day = _normalize_utc_date(ordered[-1].observed_at)
    total_days = (end_day - start_day).days + 1

    day_map = {_normalize_utc_date(p.observed_at): p.price for p in ordered}
    known_indices = [
        (day - start_day).days for day in sorted(day_map)
    ]
    known_prices = [day_map[start_day + timedelta(days=idx)] for idx in known_indices]

    filled: list[PricePoint] = []
    missing_count = 0
    last_known_price = known_prices[0]

    for offset in range(total_days):
        current_day = start_day + timedelta(days=offset)
        if current_day in day_map:
            price = day_map[current_day]
            last_known_price = price
        else:
            missing_count += 1
            if fill_method == "ffill":
                price = last_known_price
            else:
                price = float(np.interp(offset, known_indices, known_prices))
        filled.append(
            PricePoint(
                observed_at=datetime.combine(current_day, time(0, 0), tzinfo=UTC),
                price=round(price, 2),
            )
        )

    return filled, missing_count


def clip_outliers(
    points: Sequence[PricePoint],
    *,
    iqr_multiplier: float = 2.5,
) -> tuple[list[PricePoint], int]:
    """Clip extreme price spikes/drops using an IQR fence when enough history exists."""
    if len(points) < 6:
        return list(points), 0

    prices = np.array([p.price for p in points], dtype=float)
    q1, q3 = np.percentile(prices, [25.0, 75.0])
    iqr = float(q3 - q1)
    if iqr <= 0.0:
        return list(points), 0

    lower_fence = max(0.01, float(q1 - iqr_multiplier * iqr))
    upper_fence = float(q3 + iqr_multiplier * iqr)

    clipped: list[PricePoint] = []
    clipped_count = 0
    for point in points:
        bounded = min(max(point.price, lower_fence), upper_fence)
        if abs(bounded - point.price) > 1e-9:
            clipped_count += 1
        clipped.append(
            PricePoint(
                observed_at=point.observed_at,
                price=round(bounded, 2),
            )
        )
    return clipped, clipped_count


def prepare_price_history(
    history: Sequence[PricePoint],
    *,
    fill_method: str = "linear",
    aggregation: str = "last",
    iqr_multiplier: float = 2.5,
    min_points_for_ml: int = 14,
) -> PreparedTimeSeries:
    """Run full cleaning, daily resampling, outlier clipping, and quality diagnostics."""
    raw_count = len(history)
    deduped = deduplicate_and_sort(history, aggregation=aggregation)
    if not deduped:
        return PreparedTimeSeries(
            points=[],
            quality=DataQualityReport(
                raw_count=raw_count,
                clean_count=0,
                missing_days_filled=0,
                outliers_clipped=0,
                span_days=0,
                coverage_ratio=0.0,
                is_sufficient_for_ml=False,
                warnings=["No valid positive price observations were provided."],
            ),
        )

    resampled, missing_filled = resample_daily(deduped, fill_method=fill_method)
    clipped, outliers_clipped = clip_outliers(resampled, iqr_multiplier=iqr_multiplier)

    span_days = len(clipped)
    observed_days = len(deduped)
    coverage_ratio = round(observed_days / span_days, 4) if span_days > 0 else 0.0
    warnings: list[str] = []
    if observed_days < min_points_for_ml:
        warnings.append(
            f"Only {observed_days} distinct days observed; {min_points_for_ml}+ recommended for ML."
        )
    if coverage_ratio < 0.5:
        warnings.append("Sparse price history: more than half of calendar days were interpolated.")
    if outliers_clipped > 0:
        warnings.append(f"Clipped {outliers_clipped} extreme price outlier(s) via IQR fence.")

    return PreparedTimeSeries(
        points=clipped,
        quality=DataQualityReport(
            raw_count=raw_count,
            clean_count=len(clipped),
            missing_days_filled=missing_filled,
            outliers_clipped=outliers_clipped,
            span_days=span_days,
            coverage_ratio=coverage_ratio,
            is_sufficient_for_ml=len(clipped) >= min_points_for_ml and observed_days >= 6,
            warnings=warnings,
        ),
    )


def temporal_train_val_split(
    points: Sequence[PricePoint],
    *,
    val_ratio: float = 0.2,
    min_val_points: int = 3,
) -> TemporalSplit:
    """Split an ordered series into chronological train and validation sets."""
    ordered = sorted(points, key=lambda p: p.observed_at)
    if len(ordered) <= min_val_points:
        return TemporalSplit(train=list(ordered), validation=[])

    val_size = max(min_val_points, int(round(len(ordered) * val_ratio)))
    val_size = min(val_size, len(ordered) - 1)
    split_idx = len(ordered) - val_size
    return TemporalSplit(
        train=ordered[:split_idx],
        validation=ordered[split_idx:],
    )
