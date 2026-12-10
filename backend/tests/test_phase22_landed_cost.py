"""Tests for Phase 22 regional shipping and tax landed-cost estimator."""

from decimal import Decimal

from app.services.intelligence.landed_cost import (
    RegionalLandedCostEstimator,
    ShippingPolicy,
)


def test_landed_cost_estimator_applies_free_shipping_and_regional_tax() -> None:
    estimator = RegionalLandedCostEstimator()
    policy = ShippingPolicy(
        flat_rate=Decimal("9.99"),
        free_shipping_threshold=Decimal("50.00"),
        expedited_surcharge=Decimal("10.00"),
    )

    free_tx = estimator.estimate(
        Decimal("100.00"),
        region_code="US-TX",
        shipping_policy=policy,
    )
    assert free_tx.free_shipping_applied is True
    assert free_tx.shipping_cost == Decimal("0.00")
    assert free_tx.tax_amount == Decimal("6.25")
    assert free_tx.total_landed_cost == Decimal("106.25")

    tax_free_or = estimator.estimate(
        Decimal("30.00"),
        region_code="US-OR",
        shipping_policy=policy,
        expedited=True,
    )
    assert tax_free_or.free_shipping_applied is False
    assert tax_free_or.shipping_cost == Decimal("19.99")
    assert tax_free_or.tax_amount == Decimal("0.00")
    assert tax_free_or.total_landed_cost == Decimal("49.99")
