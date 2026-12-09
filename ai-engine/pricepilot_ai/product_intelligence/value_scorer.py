"""Multi-factor best-value scoring combining price, history, store trust, and reviews."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class ValueScoreResult:
    """0-100 composite value score with component breakdown and explanation."""

    overall_score: int
    price_competitiveness: float
    historical_low_proximity: float
    store_trust_component: float
    review_component: float
    tier: str
    explanation: str


def compute_value_score(
    *,
    current_price: Decimal,
    historical_low: Decimal | None,
    historical_median: Decimal | None,
    store_trust_score: float = 4.5,
    average_rating: float = 4.4,
) -> ValueScoreResult:
    """Calculate a 0-100 value score balancing price position, store trust, and ratings."""
    curr = float(current_price)
    med = float(historical_median) if historical_median and historical_median > 0 else curr
    low = float(historical_low) if historical_low and historical_low > 0 else curr

    # Price competitiveness vs median (0-40 points)
    ratio_vs_med = (med - curr) / max(med, 0.01)
    price_comp = max(0.0, min(40.0, 24.0 + ratio_vs_med * 80.0))

    # Proximity to historical low (0-30 points)
    dist_above_low = max(0.0, (curr - low) / max(low, 0.01))
    low_prox = max(0.0, min(30.0, 30.0 - dist_above_low * 75.0))

    # Store trust (0-15 points, 0-5 scale)
    trust_comp = max(0.0, min(15.0, (store_trust_score / 5.0) * 15.0))

    # Product review quality (0-15 points, 0-5 scale)
    review_comp = max(0.0, min(15.0, (average_rating / 5.0) * 15.0))

    overall = round(max(0.0, min(100.0, price_comp + low_prox + trust_comp + review_comp)))

    if overall >= 80:
        tier = "excellent"
        explanation = "Strong value: priced near its historical low from a well-rated retailer."
    elif overall >= 65:
        tier = "good"
        explanation = "Good value: competitively priced compared with recent history."
    elif overall >= 45:
        tier = "fair"
        explanation = "Fair value: close to its typical median price."
    else:
        explanation = "Below-average value: currently priced well above its recent low."
        tier = "poor"

    return ValueScoreResult(
        overall_score=overall,
        price_competitiveness=round(price_comp, 2),
        historical_low_proximity=round(low_prox, 2),
        store_trust_component=round(trust_comp, 2),
        review_component=round(review_comp, 2),
        tier=tier,
        explanation=explanation,
    )
