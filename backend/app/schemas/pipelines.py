"""Pydantic schemas for data engineering pipeline APIs."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class PipelineIngestRequest(BaseModel):
    """Request payload to execute a staged ETL ingestion run."""

    provider: str = Field(min_length=1, max_length=64)
    feed_format: Literal["json", "ndjson", "csv"] = "json"
    raw_content: str = Field(min_length=1)
    target_currency: str = Field(default="USD", min_length=3, max_length=3)


class TransformedOfferOut(BaseModel):
    """Validated and normalized offer returned by an ETL run."""

    external_id: str
    title: str
    provider: str
    normalized_price: Decimal
    target_currency: str
    landed_price: Decimal
    quality_score: float
    in_stock: bool


class PipelineIngestResponse(BaseModel):
    """Telemetry and validated offers produced by a staged ETL run."""

    provider: str
    total_input_rows: int
    parsed_count: int
    normalized_count: int
    validated_count: int
    dead_lettered_count: int
    blocked_by_traffic_guard: bool
    snapshot_written: int
    offers: list[TransformedOfferOut]


class PipelineHealthProviderOut(BaseModel):
    """Freshness and SLA health report for a single provider."""

    provider: str
    status: str
    staleness_minutes: float | None
    latest_run_at: datetime | None
    pass_rate: float | None
    dlq_backlog: int
    breaches: list[str]


class PipelineHealthResponse(BaseModel):
    """Aggregate pipeline freshness and DLQ health summary."""

    total_providers: int
    healthy_count: int
    degraded_count: int
    stale_count: int
    dlq_stats: dict[str, int]
    providers: list[PipelineHealthProviderOut]


class DLQReplayResponse(BaseModel):
    """Outcome of a dead-letter queue replay pass."""

    attempted: int
    recovered: int
    rescheduled: int
    poisoned: int
    dlq_stats: dict[str, int]
