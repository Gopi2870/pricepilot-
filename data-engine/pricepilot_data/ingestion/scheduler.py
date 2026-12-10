"""Incremental ingestion job contracts, watermarks, and priority scheduler."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta


@dataclass(slots=True)
class ProviderSyncSchedule:
    """Scheduling state and incremental watermark for a product data provider."""

    provider_key: str
    interval_minutes: int = 60
    priority: int = 5  # 1 (highest) .. 10 (lowest)
    last_success_at: datetime | None = None
    last_watermark: str | None = None
    consecutive_failures: int = 0
    next_run_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True, slots=True)
class IngestionJob:
    """Runnable ingestion job emitted by the watermark scheduler."""

    job_id: str
    provider_key: str
    since_watermark: str | None
    scheduled_at: datetime
    priority: int


class IngestionScheduler:
    """Priority-ordered incremental sync scheduler with exponential failure backoff."""

    def __init__(self, *, max_backoff_minutes: int = 720) -> None:
        self._max_backoff_minutes = max_backoff_minutes
        self._schedules: dict[str, ProviderSyncSchedule] = {}

    def register_provider(
        self,
        provider_key: str,
        *,
        interval_minutes: int = 60,
        priority: int = 5,
        initial_watermark: str | None = None,
    ) -> ProviderSyncSchedule:
        """Register or update a provider's recurring sync schedule."""
        schedule = ProviderSyncSchedule(
            provider_key=provider_key,
            interval_minutes=max(1, interval_minutes),
            priority=max(1, min(10, priority)),
            last_watermark=initial_watermark,
        )
        self._schedules[provider_key] = schedule
        return schedule

    def due_jobs(self, *, now: datetime | None = None) -> list[IngestionJob]:
        """Return all providers due to run at `now`, ordered by priority then due time."""
        current = now or datetime.now(UTC)
        due = [s for s in self._schedules.values() if s.next_run_at <= current]
        due.sort(key=lambda s: (s.priority, s.next_run_at))
        return [
            IngestionJob(
                job_id=f"job_{uuid.uuid4().hex[:12]}",
                provider_key=s.provider_key,
                since_watermark=s.last_watermark,
                scheduled_at=current,
                priority=s.priority,
            )
            for s in due
        ]

    def mark_success(
        self,
        provider_key: str,
        *,
        new_watermark: str | None = None,
        completed_at: datetime | None = None,
    ) -> ProviderSyncSchedule:
        """Advance watermark and schedule next regular interval after a successful run."""
        schedule = self._schedules[provider_key]
        now = completed_at or datetime.now(UTC)
        schedule.last_success_at = now
        if new_watermark is not None:
            schedule.last_watermark = new_watermark
        schedule.consecutive_failures = 0
        schedule.next_run_at = now + timedelta(minutes=schedule.interval_minutes)
        return schedule

    def mark_failure(
        self,
        provider_key: str,
        *,
        failed_at: datetime | None = None,
    ) -> ProviderSyncSchedule:
        """Apply exponential backoff after a failed ingestion run."""
        schedule = self._schedules[provider_key]
        now = failed_at or datetime.now(UTC)
        schedule.consecutive_failures += 1
        backoff_mins = min(
            self._max_backoff_minutes,
            schedule.interval_minutes * (2 ** (schedule.consecutive_failures - 1)),
        )
        schedule.next_run_at = now + timedelta(minutes=backoff_mins)
        return schedule
