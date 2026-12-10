"""Tests for Phase 20 data quality gates."""

import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

DATA_ENGINE_ROOT = Path(__file__).resolve().parents[2] / "data-engine"
if str(DATA_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINE_ROOT))

from pricepilot_data.validation.quality_gates import (  # noqa: E402
    DataQualityGate,
    QualityGateConfig,
)


def test_quality_gate_rejects_anomalies_and_blocked_sellers() -> None:
    gate = DataQualityGate(
        QualityGateConfig(
            max_price_jump_ratio=0.5,
            blocked_sellers={"shady-deals"},
        )
    )
    now = datetime.now(UTC)

    records = [
        {
            "external_id": "sku-1",
            "title": "Noise Cancelling Headphones",
            "price": Decimal("249.99"),
            "currency": "USD",
            "seller": "AudioDirect",
            "url": "https://example.com/sku-1",
            "captured_at": now - timedelta(hours=2),
        },
        {
            "external_id": "sku-2",
            "title": "Suspiciously Cheap Laptop",
            "price": Decimal("49.00"),
            "currency": "USD",
            "seller": "Shady-Deals",
            "captured_at": now - timedelta(hours=96),
        },
    ]

    summary = gate.evaluate_batch(
        records,
        reference_prices={"sku-1": Decimal("260.00"), "sku-2": Decimal("1200.00")},
        now=now,
    )
    assert summary.total_records == 2
    assert summary.passed_count == 1
    assert summary.failed_count == 1
    assert summary.warning_count == 1
    assert summary.pass_rate == 0.5
    codes = {issue.code for issue in summary.reports[1].issues}
    assert "price_anomaly_detected" in codes
    assert "blocked_seller" in codes
    assert "stale_record" in codes


def test_quality_gate_flags_missing_required_fields() -> None:
    gate = DataQualityGate()
    report = gate.evaluate_record({"external_id": "sku-3", "title": "", "price": "19.99"})
    assert report.passed is False
    codes = {issue.code for issue in report.issues}
    assert "missing_required_field" in codes
