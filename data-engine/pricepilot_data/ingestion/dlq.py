"""Dead-letter queue with exponential backoff replay and poison-pill isolation."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any
from uuid import uuid4


class DeadLetterStatus(StrEnum):
    """Lifecycle states for a dead-lettered ingestion item."""

    PENDING = "pending"
    RETRYING = "retrying"
    RECOVERED = "recovered"
    POISON = "poison"


@dataclass
class DeadLetterEntry:
    """Failed ingestion payload captured for inspection and bounded replay."""

    entry_id: str
    provider: str
    stage: str
    payload: dict[str, Any]
    error_message: str
    error_code: str = "ingestion_error"
    attempt_count: int = 0
    max_attempts: int = 3
    status: DeadLetterStatus = DeadLetterStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    next_retry_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True)
class ReplayReport:
    """Summary of a dead-letter queue replay pass."""

    attempted: int
    recovered: int
    rescheduled: int
    poisoned: int


class DeadLetterQueue:
    """In-memory dead-letter queue with bounded retries and poison-pill quarantine."""

    def __init__(
        self,
        *,
        max_attempts: int = 3,
        base_backoff_seconds: float = 30.0,
    ) -> None:
        self.max_attempts = max_attempts
        self.base_backoff_seconds = base_backoff_seconds
        self._entries: dict[str, DeadLetterEntry] = {}

    def enqueue(
        self,
        provider: str,
        stage: str,
        payload: dict[str, Any],
        error_message: str,
        *,
        error_code: str = "ingestion_error",
        now: datetime | None = None,
    ) -> DeadLetterEntry:
        """Record a failed payload for later replay."""
        ts = now or datetime.now(UTC)
        entry = DeadLetterEntry(
            entry_id=uuid4().hex[:12],
            provider=provider,
            stage=stage,
            payload=dict(payload),
            error_message=error_message,
            error_code=error_code,
            attempt_count=0,
            max_attempts=self.max_attempts,
            status=DeadLetterStatus.PENDING,
            created_at=ts,
            updated_at=ts,
            next_retry_at=ts,
        )
        self._entries[entry.entry_id] = entry
        return entry

    def due_entries(self, now: datetime | None = None) -> list[DeadLetterEntry]:
        """Return entries eligible for replay at the given timestamp."""
        ref = now or datetime.now(UTC)
        return [
            entry
            for entry in self._entries.values()
            if entry.status in {DeadLetterStatus.PENDING, DeadLetterStatus.RETRYING}
            and entry.next_retry_at <= ref
        ]

    def replay(
        self,
        processor: Callable[[DeadLetterEntry], bool],
        *,
        now: datetime | None = None,
    ) -> ReplayReport:
        """Attempt to reprocess due entries, backing off or poisoning failures."""
        ref = now or datetime.now(UTC)
        candidates = self.due_entries(ref)
        attempted = len(candidates)
        recovered = 0
        rescheduled = 0
        poisoned = 0

        for entry in candidates:
            entry.attempt_count += 1
            entry.updated_at = ref
            success = False
            try:
                success = bool(processor(entry))
            except Exception as exc:
                entry.error_message = str(exc)

            if success:
                entry.status = DeadLetterStatus.RECOVERED
                recovered += 1
            elif entry.attempt_count >= entry.max_attempts:
                entry.status = DeadLetterStatus.POISON
                poisoned += 1
            else:
                entry.status = DeadLetterStatus.RETRYING
                delay = self.base_backoff_seconds * (2 ** (entry.attempt_count - 1))
                entry.next_retry_at = ref + timedelta(seconds=delay)
                rescheduled += 1

        return ReplayReport(
            attempted=attempted,
            recovered=recovered,
            rescheduled=rescheduled,
            poisoned=poisoned,
        )

    def purge_recovered(self) -> int:
        """Remove recovered entries from the active queue and return removed count."""
        to_delete = [
            eid
            for eid, entry in self._entries.items()
            if entry.status == DeadLetterStatus.RECOVERED
        ]
        for eid in to_delete:
            del self._entries[eid]
        return len(to_delete)

    def stats(self) -> dict[str, int]:
        """Return counts grouped by dead-letter status."""
        counts = {status.value: 0 for status in DeadLetterStatus}
        for entry in self._entries.values():
            counts[entry.status.value] += 1
        counts["total"] = len(self._entries)
        return counts
