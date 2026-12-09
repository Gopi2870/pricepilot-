"""Unit tests for Phase 15 comparison matrix engine."""

from __future__ import annotations

from decimal import Decimal

from pricepilot_ai.product_intelligence import (
    ComparableProduct,
    build_comparison_matrix,
)


def test_build_comparison_matrix_highlights_cheapest_and_spec_winners() -> None:
    p1 = ComparableProduct(
        slug="laptop-a",
        title="Laptop A",
        brand="BrandA",
        price=Decimal("899.00"),
        specs={"ram_gb": 16, "storage_gb": 256, "wifi": "Wi-Fi 6"},
    )
    p2 = ComparableProduct(
        slug="laptop-b",
        title="Laptop B",
        brand="BrandB",
        price=Decimal("1099.00"),
        specs={"ram_gb": 32, "storage_gb": 256, "wifi": "Wi-Fi 6E"},
    )

    matrix = build_comparison_matrix([p1, p2])
    assert matrix.cheapest_slug == "laptop-a"
    rows_by_key = {r.spec_key: r for r in matrix.spec_rows}
    assert rows_by_key["ram_gb"].differs is True
    assert rows_by_key["ram_gb"].winner_slug == "laptop-b"
    assert rows_by_key["storage_gb"].differs is False
    assert rows_by_key["storage_gb"].winner_slug is None
