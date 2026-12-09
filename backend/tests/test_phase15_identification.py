"""Unit tests for Phase 15 product identification and GTIN validation."""

from __future__ import annotations

from pricepilot_ai.product_intelligence import (
    extract_asin,
    extract_model_numbers,
    identify_product,
    validate_gtin,
)


def test_validate_gtin_checks_digit_correctly() -> None:
    # Valid UPC-A (12 digits): 036000291452
    digits, valid = validate_gtin("036000-291452")
    assert digits == "036000291452"
    assert valid is True

    # Invalid check digit
    _, bad_valid = validate_gtin("036000291459")
    assert bad_valid is False

    # Wrong length
    _, short_valid = validate_gtin("12345")
    assert short_valid is False


def test_extract_asin_and_model_numbers() -> None:
    assert extract_asin("https://amazon.example.com/dp/B09XS7JWHH/ref=sr") == "B09XS7JWHH"
    assert extract_asin("No asin here") is None

    models = extract_model_numbers(
        "Sony WH-1000XM5 Wireless Headphones 30H Battery and Dell U2723QE 27in"
    )
    assert "WH-1000XM5" in models
    assert "U2723QE" in models


def test_identify_product_prefers_valid_gtin_for_fingerprint() -> None:
    id_a = identify_product(
        title="Sony WH-1000XM5 Black",
        brand="Sony",
        gtin="036000291452",
    )
    id_b = identify_product(
        title="WH-1000XM5 Wireless Headphones by Sony",
        brand="Sony",
        gtin="036000291452",
    )
    assert id_a.gtin_valid is True
    assert id_a.fingerprint == id_b.fingerprint
