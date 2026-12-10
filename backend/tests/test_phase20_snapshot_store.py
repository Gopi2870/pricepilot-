"""Tests for Phase 20 partitioned price snapshot storage."""

import sys
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

DATA_ENGINE_ROOT = Path(__file__).resolve().parents[2] / "data-engine"
if str(DATA_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINE_ROOT))

from pricepilot_data.pipelines.etl_pipeline import TransformedOffer  # noqa: E402
from pricepilot_data.storage.snapshot_store import PriceSnapshotStore  # noqa: E402


def _make_offer(sku: str, price: str, day: date) -> TransformedOffer:
    return TransformedOffer(
        external_id=sku,
        title=f"Product {sku}",
        provider="amazon",
        original_price=Decimal(price),
        original_currency="USD",
        normalized_price=Decimal(price),
        target_currency="USD",
        landed_price=Decimal(price),
        quality_score=1.0,
        captured_at=datetime(day.year, day.month, day.day, 12, 0, tzinfo=UTC),
    )


def test_snapshot_store_deduplicates_persists_and_prunes(tmp_path: Path) -> None:
    store = PriceSnapshotStore(base_dir=tmp_path)
    d_old = date(2026, 11, 1)
    d_new = date(2026, 12, 10)

    res1 = store.write_offers(
        "amazon",
        [_make_offer("sku-1", "99.00", d_old), _make_offer("sku-1", "99.00", d_old)],
        snapshot_date=d_old,
    )
    assert res1.written_count == 1
    assert res1.skipped_duplicates == 1

    res2 = store.write_offers(
        "amazon",
        [_make_offer("sku-1", "89.00", d_new)],
        snapshot_date=d_new,
    )
    assert res2.written_count == 1
    assert store.latest_price_for_sku("amazon", "sku-1") == Decimal("89.00")

    # Verify disk reload on a fresh store instance
    reloaded = PriceSnapshotStore(base_dir=tmp_path)
    rows = reloaded.read_partition("amazon", d_new)
    assert len(rows) == 1
    assert rows[0].normalized_price == "89.00"

    pruned = store.prune_older_than(retention_days=30, now=d_new)
    assert pruned == 1
    assert store.read_partition("amazon", d_old) == []
