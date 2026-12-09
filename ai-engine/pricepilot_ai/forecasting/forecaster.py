"""Time-series price forecasting using scikit-learn ensembles and seasonal features."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor


@dataclass(frozen=True, slots=True)
class PricePoint:
    """Single historical price observation."""

    observed_at: datetime
    price: float


@dataclass(frozen=True, slots=True)
class ForecastResult:
    """Predicted future price, confidence interval, and purchase timing advice."""

    horizon_days: int
    predicted_price: Decimal
    lower_bound: Decimal
    upper_bound: Decimal
    confidence_score: float
    recommendation_action: str
    explanation: str
    algorithm: str
    predicted_for_date: datetime


def _build_feature_row(
    index: int,
    observed_at: datetime,
    prices: list[float],
) -> list[float]:
    """Construct lag, rolling-window, and calendar seasonality features."""
    prev_1 = prices[index - 1] if index >= 1 else prices[0]
    prev_2 = prices[index - 2] if index >= 2 else prev_1
    window = prices[max(0, index - 4) : index] or [prices[0]]
    rolling_mean = float(np.mean(window))
    rolling_std = float(np.std(window))
    day_of_week = float(observed_at.weekday())
    month = float(observed_at.month)
    return [float(index), prev_1, prev_2, rolling_mean, rolling_std, day_of_week, month]


def forecast_price(
    history: list[PricePoint],
    *,
    horizon_days: int = 14,
) -> ForecastResult:
    """Forecast price over horizon_days using an ensemble of Random Forest and Gradient Boosting."""
    ordered = sorted(history, key=lambda p: p.observed_at)
    now = datetime.now(UTC)
    target_date = now + timedelta(days=horizon_days)

    if len(ordered) < 4:
        fallback = Decimal(str(round(ordered[-1].price if ordered else 0.0, 2)))
        spread = (fallback * Decimal("0.05")).quantize(Decimal("0.01"))
        return ForecastResult(
            horizon_days=horizon_days,
            predicted_price=fallback,
            lower_bound=max(Decimal("0.00"), fallback - spread),
            upper_bound=fallback + spread,
            confidence_score=0.45,
            recommendation_action="neutral",
            explanation=(
                "We haven't collected enough price history for a high-confidence forecast yet."
            ),
            algorithm="insufficient_history_baseline",
            predicted_for_date=target_date,
        )

    prices = [p.price for p in ordered]
    features = np.array(
        [_build_feature_row(i, ordered[i].observed_at, prices) for i in range(1, len(ordered))]
    )
    targets = np.array(prices[1:])

    rf = RandomForestRegressor(n_estimators=40, max_depth=4, random_state=42)
    gb = GradientBoostingRegressor(
        n_estimators=40, max_depth=3, learning_rate=0.08, random_state=42
    )
    rf.fit(features, targets)
    gb.fit(features, targets)

    # Iterative multi-step rollout
    roll_prices = list(prices)
    current_dt = ordered[-1].observed_at
    steps = max(1, horizon_days // 3)
    for _step in range(steps):
        current_dt = current_dt + timedelta(days=3)
        row = np.array(
            [_build_feature_row(len(roll_prices), current_dt, roll_prices)]
        )
        pred_rf = float(rf.predict(row)[0])
        pred_gb = float(gb.predict(row)[0])
        next_price = max(0.01, 0.5 * pred_rf + 0.5 * pred_gb)
        roll_prices.append(next_price)

    predicted_val = roll_prices[-1]
    current_price = prices[-1]
    volatility = float(np.std(prices))
    margin = max(1.0, volatility * 0.85)

    # Confidence scales inversely with relative volatility and grows with sample count
    rel_vol = volatility / max(current_price, 1.0)
    sample_factor = min(1.0, len(ordered) / 12.0)
    raw_conf = (0.90 - rel_vol * 1.5) * (0.75 + 0.25 * sample_factor)
    confidence = round(max(0.50, min(0.94, raw_conf)), 3)

    pct_change = ((predicted_val - current_price) / max(current_price, 0.01)) * 100.0
    if pct_change <= -2.5:
        action = "wait"
        explanation = (
            f"Our forecast expects prices to ease by about {abs(pct_change):.1f}% over the next "
            f"{horizon_days} days. Waiting could save you money."
        )
    elif pct_change >= 2.5 or current_price <= min(prices) * 1.02:
        action = "buy_now"
        explanation = (
            "Today's price is right near its recent low and models expect prices to firm up—"
            "buying now looks like a solid move."
        )
    else:
        action = "neutral"
        explanation = (
            f"Prices look steady over the next {horizon_days} days, with minimal expected movement."
        )

    pred_dec = Decimal(str(round(predicted_val, 2)))
    margin_dec = Decimal(str(round(margin, 2)))
    return ForecastResult(
        horizon_days=horizon_days,
        predicted_price=pred_dec,
        lower_bound=max(Decimal("0.01"), pred_dec - margin_dec),
        upper_bound=pred_dec + margin_dec,
        confidence_score=confidence,
        recommendation_action=action,
        explanation=explanation,
        algorithm="rf_gbr_ensemble_v1",
        predicted_for_date=target_date,
    )


def evaluate_forecast_accuracy(actual: list[float], predicted: list[float]) -> dict[str, float]:
    """Compute MAE, RMSE, and MAPE evaluation metrics for model monitoring."""
    if not actual or len(actual) != len(predicted):
        return {"mae": 0.0, "rmse": 0.0, "mape": 0.0}
    y_true = np.array(actual, dtype=float)
    y_pred = np.array(predicted, dtype=float)
    errors = np.abs(y_true - y_pred)
    mae = float(np.mean(errors))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    mape = float(np.mean(errors / np.maximum(y_true, 1e-6)) * 100.0)
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "mape": round(mape, 4),
    }
