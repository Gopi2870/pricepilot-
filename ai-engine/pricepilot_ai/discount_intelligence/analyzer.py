"""Genuine discount verification and suspicious price-movement detection."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from statistics import median


@dataclass(frozen=True, slots=True)
class DiscountAssessment:
    """Result of verifying a claimed discount against historical prices."""

    genuine_score: int
    is_genuine_deal: bool
    suspicious_list_inflation: bool
    savings_vs_median: Decimal
    verdict: str


def analyze_discount(
    *,
    current_price: Decimal,
    original_price: Decimal | None,
    historical_prices: list[Decimal],
) -> DiscountAssessment:
    """Evaluate whether a current price is a genuine discount vs inflated list price."""
    if not historical_prices:
        return DiscountAssessment(
            genuine_score=50,
            is_genuine_deal=False,
            suspicious_list_inflation=False,
            savings_vs_median=Decimal("0.00"),
            verdict="We haven't collected enough price history to verify this discount yet.",
        )

    ordered = sorted(historical_prices)
    med = Decimal(str(median([float(p) for p in ordered]))).quantize(Decimal("0.01"))
    p90_idx = min(len(ordered) - 1, int(len(ordered) * 0.9))
    p90 = ordered[p90_idx]

    suspicious = False
    if original_price is not None and original_price > p90 * Decimal("1.15"):
        suspicious = True

    savings = (med - current_price).quantize(Decimal("0.01"))
    pct_below_median = float((savings / med) * Decimal(100)) if med > 0 else 0.0

    score = 50 + round(pct_below_median * 2.5)
    if suspicious:
        score -= 20
    if current_price <= ordered[0]:
        score += 15
    score = max(0, min(100, score))

    is_genuine = score >= 65 and savings > Decimal("0.00")

    if suspicious and not is_genuine:
        verdict = (
            "The crossed-out list price looks higher than what this item usually sells for. "
            "Treat the advertised percentage with caution."
        )
    elif is_genuine:
        verdict = (
            f"Verified deal: currently ${savings} below its typical ${med} median price."
        )
    elif savings > Decimal("0.00"):
        verdict = f"Slightly below its ${med} typical price (saves ${savings})."
    else:
        verdict = f"Priced near or above its typical ${med} median."

    return DiscountAssessment(
        genuine_score=score,
        is_genuine_deal=is_genuine,
        suspicious_list_inflation=suspicious,
        savings_vs_median=savings,
        verdict=verdict,
    )
