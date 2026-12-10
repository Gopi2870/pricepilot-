"""Partitioned price snapshot storage with checksum deduplication and retention pruning."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from pricepilot_data.pipelines.etl_pipeline import TransformedOffer


@dataclass(frozen=True)
class PriceSnapshotRecord:
    """Immutable price snapshot entry stored in a dated provider partition."""

    external_id: str
    provider: str
    title: str
    normalized_price: str
    target_currency: str
    landed_price: str
    quality_score: float
    in_stock: bool
    captured_at: str
    checksum: str

    @classmethod
    def from_offer(cls, offer: TransformedOffer) -> PriceSnapshotRecord:
        """Create a snapshot record with deterministic content checksum from an offer."""
        payload = {
            "external_id": offer.external_id,
            "provider": offer.provider,
            "normalized_price": str(offer.normalized_price),
            "target_currency": offer.target_currency,
            "landed_price": str(offer.landed_price),
            "in_stock": offer.in_stock,
        }
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        return cls(
            external_id=offer.external_id,
            provider=offer.provider,
            title=offer.title,
            normalized_price=str(offer.normalized_price),
            target_currency=offer.target_currency,
            landed_price=str(offer.landed_price),
            quality_score=offer.quality_score,
            in_stock=offer.in_stock,
            captured_at=offer.captured_at.isoformat(),
            checksum=digest,
        )


@dataclass(frozen=True)
class SnapshotWriteResult:
    """Outcome of writing a batch of offers into a snapshot partition."""

    provider: str
    partition_date: str
    written_count: int
    skipped_duplicates: int
    partition_path: str | None = None


class PriceSnapshotStore:
    """Stores dated NDJSON price snapshots with idempotent checksum deduplication."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir
        self._partitions: dict[tuple[str, str], list[PriceSnapshotRecord]] = {}
        self._seen_keys: dict[tuple[str, str], set[tuple[str, str]]] = {}

    def write_offers(
        self,
        provider: str,
        offers: list[TransformedOffer],
        *,
        snapshot_date: date | None = None,
    ) -> SnapshotWriteResult:
        """Persist offers into the provider's dated snapshot partition."""
        part_date = (snapshot_date or datetime.now(UTC).date()).isoformat()
        key = (provider, part_date)
        bucket = self._partitions.setdefault(key, [])
        seen = self._seen_keys.setdefault(key, set())

        new_records: list[PriceSnapshotRecord] = []
        skipped = 0
        for offer in offers:
            rec = PriceSnapshotRecord.from_offer(offer)
            dedup_key = (rec.external_id, rec.checksum)
            if dedup_key in seen:
                skipped += 1
                continue
            seen.add(dedup_key)
            bucket.append(rec)
            new_records.append(rec)

        part_path_str: str | None = None
        if self.base_dir is not None:
            part_dir = self.base_dir / provider
            part_dir.mkdir(parents=True, exist_ok=True)
            part_file = part_dir / f"{part_date}.ndjson"
            with part_file.open("a", encoding="utf-8") as handle:
                for rec in new_records:
                    handle.write(json.dumps(asdict(rec)) + "\n")
            part_path_str = str(part_file)

        return SnapshotWriteResult(
            provider=provider,
            partition_date=part_date,
            written_count=len(new_records),
            skipped_duplicates=skipped,
            partition_path=part_path_str,
        )

    def read_partition(self, provider: str, snapshot_date: date | str) -> list[PriceSnapshotRecord]:
        """Read all snapshot records for a provider and date."""
        part_date = snapshot_date.isoformat() if isinstance(snapshot_date, date) else snapshot_date
        key = (provider, part_date)
        if key in self._partitions:
            return list(self._partitions[key])

        if self.base_dir is not None:
            part_file = self.base_dir / provider / f"{part_date}.ndjson"
            if part_file.exists():
                loaded: list[PriceSnapshotRecord] = []
                for line in part_file.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    data: dict[str, Any] = json.loads(line)
                    loaded.append(PriceSnapshotRecord(**data))
                self._partitions[key] = loaded
                return list(loaded)
        return []

    def latest_price_for_sku(self, provider: str, external_id: str) -> Decimal | None:
        """Return the most recent normalized price recorded for a SKU."""
        matching_dates = sorted(
            (part_date for (prov, part_date) in self._partitions if prov == provider),
            reverse=True,
        )
        for part_date in matching_dates:
            records = self._partitions[(provider, part_date)]
            for rec in reversed(records):
                if rec.external_id == external_id:
                    return Decimal(rec.normalized_price)
        return None

    def prune_older_than(self, retention_days: int, *, now: date | None = None) -> int:
        """Remove partitions older than retention_days and return count pruned."""
        cutoff = (now or datetime.now(UTC).date()) - timedelta(days=retention_days)
        to_remove = [
            key
            for key in self._partitions
            if date.fromisoformat(key[1]) < cutoff
        ]
        for key in to_remove:
            del self._partitions[key]
            self._seen_keys.pop(key, None)
            if self.base_dir is not None:
                part_file = self.base_dir / key[0] / f"{key[1]}.ndjson"
                if part_file.exists():
                    part_file.unlink()
        return len(to_remove)
