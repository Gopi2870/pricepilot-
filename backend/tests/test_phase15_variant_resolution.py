"""Unit tests for Phase 15 variant attribute extraction and compatibility scoring."""

from __future__ import annotations

from pricepilot_ai.product_intelligence import (
    extract_variant_attributes,
    score_variant_compatibility,
)


def test_extract_variant_attributes_normalizes_color_ram_storage_size() -> None:
    attrs = extract_variant_attributes("Apple MacBook Air 13.6-inch Midnight Black 16GB RAM 256GB")
    assert attrs["color"] == "black"
    assert attrs["ram"] == "16GB"
    assert attrs["storage"] == "256GB"
    assert attrs["size"] == "13.6in"


def test_score_variant_compatibility_rejects_mismatched_storage_or_color() -> None:
    match = score_variant_compatibility(
        {"color": "black", "storage": "256GB"},
        {"color": "Black", "storage": "256gb"},
    )
    assert match.is_compatible is True
    assert match.mismatched_attributes == ()
    assert match.confidence >= 0.85

    mismatch = score_variant_compatibility(
        {"color": "black", "storage": "256GB"},
        {"color": "black", "storage": "512GB"},
    )
    assert mismatch.is_compatible is False
    assert mismatch.mismatched_attributes == ("storage",)
