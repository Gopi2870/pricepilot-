"""Unit tests for Phase 15 product normalization."""

from __future__ import annotations

from pricepilot_ai.product_intelligence import (
    canonicalize_brand,
    normalize_product_title,
    standardize_units,
    strip_marketing_noise,
)


def test_canonicalize_brand_handles_aliases() -> None:
    assert canonicalize_brand("Hewlett-Packard.") == "HP"
    assert canonicalize_brand("Apple Inc.") == "Apple"
    assert canonicalize_brand("Sony Corporation") == "Sony"
    assert canonicalize_brand("Logitech") == "Logitech"


def test_standardize_units_and_noise_stripping() -> None:
    raw = "MacBook Air 13.6-inch 16 gb 256 gb [Brand New] FREE SHIPPING"
    cleaned = strip_marketing_noise(raw)
    assert "FREE SHIPPING" not in cleaned
    assert "Brand New" not in cleaned
    assert standardize_units(cleaned) == "MacBook Air 13.6in 16GB 256GB"


def test_normalize_product_title_prepends_canonical_brand_when_missing() -> None:
    result = normalize_product_title("UltraSharp 27-inch 120 hz Monitor", brand="Dell Inc.")
    assert result == "Dell UltraSharp 27in 120Hz Monitor"
