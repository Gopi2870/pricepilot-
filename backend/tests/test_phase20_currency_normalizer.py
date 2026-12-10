"""Tests for Phase 20 multi-currency parser and normalizer."""

import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

DATA_ENGINE_ROOT = Path(__file__).resolve().parents[2] / "data-engine"
if str(DATA_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINE_ROOT))

from pricepilot_data.normalization.currency import CurrencyNormalizer, CurrencyParseError  # noqa: E402


def test_parse_locale_formats_and_convert_to_usd() -> None:
    normalizer = CurrencyNormalizer(base_currency="USD")

    eu = normalizer.normalize("€1.299,99", shipping="€10,00")
    assert eu.original_currency == "EUR"
    assert eu.original_amount == Decimal("1299.99")
    assert eu.target_currency == "USD"
    assert eu.normalized_amount == Decimal("1410.49")
    assert eu.shipping_amount == Decimal("10.85")
    assert eu.landed_amount == Decimal("1421.34")
    assert eu.rate_stale is False

    inr = normalizer.normalize("₹89,999")
    assert inr.original_currency == "INR"
    assert inr.original_amount == Decimal("89999")
    assert inr.normalized_amount == Decimal("1070.99")


def test_currency_normalizer_detects_stale_rates_and_rejects_invalid_inputs() -> None:
    old_time = datetime.now(UTC) - timedelta(hours=48)
    normalizer = CurrencyNormalizer(rates_updated_at=old_time)

    res = normalizer.normalize("£100.00")
    assert res.rate_stale is True
    assert res.normalized_amount == Decimal("127.00")

    with pytest.raises(CurrencyParseError):
        normalizer.normalize("not-a-price")
