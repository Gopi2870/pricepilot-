"""Regional shipping, free-threshold, and sales/VAT tax landed-cost estimator."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

REGIONAL_TAX_RATES: dict[str, Decimal] = {
    "US-CA": Decimal("0.0725"),
    "US-NY": Decimal("0.0800"),
    "US-TX": Decimal("0.0625"),
    "US-OR": Decimal("0.0000"),
    "US-DE": Decimal("0.0000"),
    "UK": Decimal("0.2000"),
    "EU-DE": Decimal("0.1900"),
    "IN": Decimal("0.1800"),
}


@dataclass(frozen=True)
class ShippingPolicy:
    """Store shipping rate card and free-shipping threshold."""

    flat_rate: Decimal = Decimal("7.99")
    free_shipping_threshold: Decimal | None = Decimal("50.00")
    expedited_surcharge: Decimal = Decimal("12.00")


@dataclass(frozen=True)
class LandedCostEstimate:
    """Full checkout cost breakdown for an offer in a target region."""

    item_price: Decimal
    shipping_cost: Decimal
    tax_amount: Decimal
    total_landed_cost: Decimal
    free_shipping_applied: bool
    tax_rate: Decimal
    region_code: str


class RegionalLandedCostEstimator:
    """Estimates total checkout cost across shipping rules and regional tax rates."""

    def __init__(self, tax_rates: dict[str, Decimal] | None = None) -> None:
        self.tax_rates = {
            k.upper(): v for k, v in (tax_rates or REGIONAL_TAX_RATES).items()
        }

    @staticmethod
    def _quantize(value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def estimate(
        self,
        item_price: Decimal,
        *,
        region_code: str = "US-TX",
        shipping_policy: ShippingPolicy | None = None,
        expedited: bool = False,
        tax_included: bool = False,
    ) -> LandedCostEstimate:
        """Compute shipping, tax, and total landed cost for a single offer."""
        price = self._quantize(max(Decimal("0.00"), item_price))
        policy = shipping_policy or ShippingPolicy()
        code = region_code.upper().strip()
        tax_rate = self.tax_rates.get(code, Decimal("0.0000"))

        free_applied = (
            policy.free_shipping_threshold is not None
            and price >= policy.free_shipping_threshold
        )
        base_shipping = Decimal("0.00") if free_applied else policy.flat_rate
        if expedited:
            base_shipping += policy.expedited_surcharge
        shipping_cost = self._quantize(base_shipping)

        if tax_included:
            tax_amount = Decimal("0.00")
        else:
            tax_amount = self._quantize((price + shipping_cost) * tax_rate)

        total = self._quantize(price + shipping_cost + tax_amount)
        return LandedCostEstimate(
            item_price=price,
            shipping_cost=shipping_cost,
            tax_amount=tax_amount,
            total_landed_cost=total,
            free_shipping_applied=free_applied,
            tax_rate=tax_rate,
            region_code=code,
        )
