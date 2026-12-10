"""Tests for Phase 20 staged ETL pipeline."""

import json
import sys
from decimal import Decimal
from pathlib import Path

DATA_ENGINE_ROOT = Path(__file__).resolve().parents[2] / "data-engine"
if str(DATA_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINE_ROOT))

from pricepilot_data.ingestion.dlq import DeadLetterQueue  # noqa: E402
from pricepilot_data.pipelines.etl_pipeline import StagedETLPipeline  # noqa: E402
from pricepilot_data.validation.quality_gates import (  # noqa: E402
    DataQualityGate,
    QualityGateConfig,
)


def test_staged_etl_pipeline_processes_valid_offers_and_routes_failures_to_dlq() -> None:
    dlq = DeadLetterQueue()
    gate = DataQualityGate(QualityGateConfig(blocked_sellers={"bad-vendor"}))
    pipeline = StagedETLPipeline(target_currency="USD", quality_gate=gate, dlq=dlq)

    payload = json.dumps(
        [
            {
                "external_id": "sku-100",
                "title": "Mechanical Keyboard",
                "price": "100.00",
                "currency": "EUR",
                "seller": "KeyStore",
                "url": "https://example.com/sku-100",
            },
            {
                "external_id": "sku-101",
                "title": "Blocked Offer",
                "price": "50.00",
                "currency": "USD",
                "seller": "bad-vendor",
                "url": "https://example.com/sku-101",
            },
            {
                "external_id": "",
                "title": "Broken Row",
                "price": "19.99",
            },
        ]
    )

    result = pipeline.run_feed(provider="mock-feed", raw_content=payload, feed_format="json")
    assert result.total_input_rows == 3
    assert result.parsed_count == 2
    assert result.validated_count == 1
    assert result.dead_lettered_count == 2
    assert result.offers[0].external_id == "sku-100"
    assert result.offers[0].normalized_price == Decimal("108.50")
    assert dlq.stats()["pending"] == 2
