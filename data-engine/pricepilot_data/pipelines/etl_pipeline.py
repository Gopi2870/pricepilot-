"""Staged ETL pipeline orchestrating feed parsing, currency normalization, and quality gates."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from pricepilot_data.ingestion.dlq import DeadLetterQueue
from pricepilot_data.ingestion.feed_parser import (
    FeedParseBatch,
    parse_csv_feed,
    parse_json_feed,
)
from pricepilot_data.ingestion.rate_limiter import ProviderTrafficGuard
from pricepilot_data.normalization.currency import CurrencyNormalizer, CurrencyParseError
from pricepilot_data.validation.quality_gates import DataQualityGate, QualityReport


@dataclass(frozen=True)
class TransformedOffer:
    """Validated and currency-normalized offer ready for storage."""

    external_id: str
    title: str
    provider: str
    original_price: Decimal
    original_currency: str
    normalized_price: Decimal
    target_currency: str
    landed_price: Decimal
    quality_score: float
    seller: str | None = None
    brand: str | None = None
    url: str | None = None
    in_stock: bool = True
    captured_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class ETLRunResult:
    """Telemetry and output summary for a single ETL pipeline execution."""

    provider: str
    total_input_rows: int
    parsed_count: int
    normalized_count: int
    validated_count: int
    dead_lettered_count: int
    blocked_by_traffic_guard: bool = False
    offers: list[TransformedOffer] = field(default_factory=list)
    quality_reports: list[QualityReport] = field(default_factory=list)
    duration_ms: float = 0.0


class StagedETLPipeline:
    """Executes Parse -> Normalize -> Validate -> DLQ stages for raw provider feeds."""

    def __init__(
        self,
        *,
        target_currency: str = "USD",
        normalizer: CurrencyNormalizer | None = None,
        quality_gate: DataQualityGate | None = None,
        dlq: DeadLetterQueue | None = None,
        traffic_guard: ProviderTrafficGuard | None = None,
    ) -> None:
        self.target_currency = target_currency.upper().strip()
        self.normalizer = normalizer or CurrencyNormalizer(base_currency=self.target_currency)
        self.quality_gate = quality_gate or DataQualityGate()
        self.dlq = dlq or DeadLetterQueue()
        self.traffic_guard = traffic_guard

    def run_feed(
        self,
        *,
        provider: str,
        raw_content: str,
        feed_format: str = "json",
        field_map: dict[str, str] | None = None,
        reference_prices: dict[str, Decimal | float] | None = None,
        now: datetime | None = None,
    ) -> ETLRunResult:
        """Run all ETL stages against a raw CSV, JSON, or NDJSON payload."""
        started = datetime.now(UTC)
        ref_now = now or started

        if self.traffic_guard is not None and not self.traffic_guard.allow_request(provider):
            return ETLRunResult(
                provider=provider,
                total_input_rows=0,
                parsed_count=0,
                normalized_count=0,
                validated_count=0,
                dead_lettered_count=0,
                blocked_by_traffic_guard=True,
                duration_ms=0.0,
            )

        parse_batch = self._parse(raw_content, feed_format=feed_format, field_map=field_map)
        for err in parse_batch.errors:
            self.dlq.enqueue(
                provider=provider,
                stage="parse",
                payload={"row_number": err.row_number, "raw": err.raw_payload},
                error_message=err.reason,
                error_code="feed_parse_error",
                now=ref_now,
            )

        offers: list[TransformedOffer] = []
        reports: list[QualityReport] = []
        normalized_count = 0
        dlq_count = len(parse_batch.errors)
        refs = reference_prices or {}

        for rec in parse_batch.records:
            try:
                norm = self.normalizer.normalize(
                    rec.price,
                    source_currency=rec.currency,
                    target_currency=self.target_currency,
                    now=ref_now,
                )
            except CurrencyParseError as exc:
                self.dlq.enqueue(
                    provider=provider,
                    stage="normalize",
                    payload={"external_id": rec.external_id, "raw": rec.raw},
                    error_message=str(exc),
                    error_code="currency_normalization_error",
                    now=ref_now,
                )
                dlq_count += 1
                continue

            seller_val = rec.raw.get("seller")
            seller = str(seller_val) if seller_val is not None else None
            brand_val = rec.raw.get("brand")
            brand = str(brand_val) if brand_val is not None else None
            in_stock = bool(rec.raw.get("in_stock", True))

            normalized_count += 1
            candidate: dict[str, Any] = {
                "external_id": rec.external_id,
                "title": rec.title,
                "price": norm.normalized_amount,
                "currency": norm.target_currency,
                "seller": seller,
                "url": rec.url,
                "captured_at": ref_now,
            }
            report = self.quality_gate.evaluate_record(
                candidate,
                reference_price=refs.get(rec.external_id),
                now=ref_now,
            )
            reports.append(report)

            if not report.passed:
                reason = "; ".join(
                    issue.message for issue in report.issues if issue.severity == "error"
                )
                self.dlq.enqueue(
                    provider=provider,
                    stage="validate",
                    payload={"external_id": rec.external_id, "raw": rec.raw},
                    error_message=reason or "Quality gate rejected record",
                    error_code="quality_gate_failed",
                    now=ref_now,
                )
                dlq_count += 1
                continue

            offers.append(
                TransformedOffer(
                    external_id=rec.external_id,
                    title=rec.title,
                    provider=provider,
                    original_price=norm.original_amount,
                    original_currency=norm.original_currency,
                    normalized_price=norm.normalized_amount,
                    target_currency=norm.target_currency,
                    landed_price=norm.landed_amount,
                    quality_score=report.score,
                    seller=seller,
                    brand=brand,
                    url=rec.url,
                    in_stock=in_stock,
                    captured_at=ref_now,
                )
            )

        if self.traffic_guard is not None:
            self.traffic_guard.record_success(provider)

        elapsed_ms = round((datetime.now(UTC) - started).total_seconds() * 1000, 3)
        total_input = (
            len(parse_batch.records) + len(parse_batch.errors) + parse_batch.duplicates_skipped
        )
        return ETLRunResult(
            provider=provider,
            total_input_rows=total_input,
            parsed_count=len(parse_batch.records),
            normalized_count=normalized_count,
            validated_count=len(offers),
            dead_lettered_count=dlq_count,
            offers=offers,
            quality_reports=reports,
            duration_ms=elapsed_ms,
        )

    @staticmethod
    def _parse(
        raw_content: str,
        *,
        feed_format: str,
        field_map: dict[str, str] | None,
    ) -> FeedParseBatch:
        fmt = feed_format.lower().strip()
        if fmt == "csv":
            return parse_csv_feed(raw_content, field_map=field_map)
        if fmt in {"json", "ndjson"}:
            return parse_json_feed(raw_content, field_map=field_map)
        raise ValueError(f"Unsupported feed format: {feed_format}")
