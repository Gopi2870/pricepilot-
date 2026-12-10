"""Tests for Phase 20 dead-letter queue."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

DATA_ENGINE_ROOT = Path(__file__).resolve().parents[2] / "data-engine"
if str(DATA_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINE_ROOT))

from pricepilot_data.ingestion.dlq import DeadLetterQueue, DeadLetterStatus  # noqa: E402


def test_dlq_replay_recovers_and_poisons_exhausted_entries() -> None:
    t0 = datetime(2026, 12, 10, 10, 0, tzinfo=UTC)
    dlq = DeadLetterQueue(max_attempts=2, base_backoff_seconds=30.0)

    e_recover = dlq.enqueue("amazon", "normalize", {"sku": "A1"}, "timeout", now=t0)
    e_poison = dlq.enqueue("bestbuy", "validate", {"sku": "B2"}, "bad payload", now=t0)

    # First pass: A1 succeeds, B2 fails and reschedules
    r1 = dlq.replay(lambda entry: entry.entry_id == e_recover.entry_id, now=t0)
    assert r1.attempted == 2
    assert r1.recovered == 1
    assert r1.rescheduled == 1
    assert r1.poisoned == 0
    assert e_recover.status == DeadLetterStatus.RECOVERED
    assert e_poison.status == DeadLetterStatus.RETRYING

    # Before backoff elapses, B2 is not due
    r2 = dlq.replay(lambda _entry: False, now=t0 + timedelta(seconds=10))
    assert r2.attempted == 0

    # After backoff elapses, B2 fails again and becomes POISON
    r3 = dlq.replay(lambda _entry: False, now=t0 + timedelta(seconds=35))
    assert r3.attempted == 1
    assert r3.poisoned == 1
    assert e_poison.status == DeadLetterStatus.POISON

    assert dlq.purge_recovered() == 1
    assert dlq.stats()["total"] == 1
