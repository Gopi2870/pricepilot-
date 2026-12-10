"""Tests for Phase 20 PR #71: ingestion job contracts and watermark scheduler."""

from datetime import UTC, datetime, timedelta

from pricepilot_data.ingestion.scheduler import IngestionScheduler


def test_scheduler_orders_due_jobs_by_priority_and_updates_watermarks() -> None:
    scheduler = IngestionScheduler()
    scheduler.register_provider("ebay", interval_minutes=60, priority=4, initial_watermark="wm-1")
    scheduler.register_provider("bestbuy", interval_minutes=30, priority=1)

    t0 = datetime.now(UTC)
    due = scheduler.due_jobs(now=t0 + timedelta(seconds=5))
    assert [j.provider_key for j in due] == ["bestbuy", "ebay"]
    assert due[1].since_watermark == "wm-1"

    scheduler.mark_success("bestbuy", new_watermark="wm-bb-2", completed_at=t0)
    due_after = scheduler.due_jobs(now=t0 + timedelta(minutes=10))
    assert [j.provider_key for j in due_after] == ["ebay"]


def test_scheduler_applies_exponential_backoff_on_failures() -> None:
    scheduler = IngestionScheduler(max_backoff_minutes=240)
    scheduler.register_provider("amazon", interval_minutes=15, priority=2)

    t0 = datetime(2026, 3, 1, 12, 0, tzinfo=UTC)
    s1 = scheduler.mark_failure("amazon", failed_at=t0)
    assert s1.consecutive_failures == 1
    assert s1.next_run_at == t0 + timedelta(minutes=15)

    s2 = scheduler.mark_failure("amazon", failed_at=t0)
    assert s2.consecutive_failures == 2
    assert s2.next_run_at == t0 + timedelta(minutes=30)
