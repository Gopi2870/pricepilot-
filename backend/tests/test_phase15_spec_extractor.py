"""Unit tests for Phase 15 structured specification extraction."""

from __future__ import annotations

from pricepilot_ai.product_intelligence import extract_specifications


def test_extract_specifications_from_laptop_and_monitor_text() -> None:
    specs = extract_specifications(
        title="Dell UltraSharp 27 4K Monitor 120Hz",
        description="Features 90W USB-C Power Delivery and Wi-Fi 6E dock.",
    )
    assert specs["resolution"] == "3840x2160 (4K)"
    assert specs["refresh_rate_hz"] == 120
    assert specs["usb_c_pd_watts"] == 90
    assert specs["wifi"] == "Wi-Fi 6E"


def test_extract_specifications_preserves_explicit_existing_specs() -> None:
    specs = extract_specifications(
        title="Sony WH-1000XM5 Wireless Noise-Canceling Headphones 30-hour battery",
        description="Bluetooth 5.2 multipoint.",
        existing_specs={"battery_hours": 32},
    )
    assert specs["anc"] is True
    assert specs["bluetooth"] == "5.2"
    assert specs["battery_hours"] == 32
