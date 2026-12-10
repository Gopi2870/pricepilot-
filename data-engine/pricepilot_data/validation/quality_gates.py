"""Data quality gates for validating ingested product and price records."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class QualityIssue:
    """Single validation finding raised by a data quality gate."""

    field: str
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class QualityReport:
    """Validation outcome for a single ingested record."""

    record_id: str
    passed: bool
    issues: list[QualityIssue] = field(default_factory=list)
    score: float = 1.0


@dataclass(frozen=True)
class BatchQualitySummary:
    """Aggregate quality summary across a batch of ingested records."""

    total_records: int
    passed_count: int
    failed_count: int
    warning_count: int
    pass_rate: float
    reports: list[QualityReport] = field(default_factory=list)


@dataclass
class QualityGateConfig:
    """Configurable thresholds for ingestion data quality checks."""

    min_price: Decimal = Decimal("0.01")
    max_price: Decimal = Decimal("250000.00")
    max_price_jump_ratio: float = 0.85
    max_age_hours: int = 72
    required_fields: tuple[str, ...] = ("external_id", "title", "price", "currency")
    blocked_sellers: set[str] = field(default_factory=set)


class DataQualityGate:
    """Evaluates normalized product/price records before persistence."""

    def __init__(self, config: QualityGateConfig | None = None) -> None:
        self.config = config or QualityGateConfig()

    def evaluate_record(
        self,
        record: dict[str, Any],
        *,
        reference_price: Decimal | float | None = None,
        now: datetime | None = None,
    ) -> QualityReport:
        """Run all quality rules against a single normalized record."""
        issues: list[QualityIssue] = []
        record_id = str(record.get("external_id") or record.get("id") or "unknown")

        for field_name in self.config.required_fields:
            val = record.get(field_name)
            if val is None or (isinstance(val, str) and not val.strip()):
                issues.append(
                    QualityIssue(
                        field=field_name,
                        code="missing_required_field",
                        severity="error",
                        message=f"Required field '{field_name}' is missing or empty.",
                    )
                )

        price_val = self._to_decimal(record.get("price"))
        if price_val is None:
            if record.get("price") is not None:
                issues.append(
                    QualityIssue(
                        field="price",
                        code="invalid_price_type",
                        severity="error",
                        message="Price must be a valid decimal number.",
                    )
                )
        else:
            if price_val < self.config.min_price or price_val > self.config.max_price:
                issues.append(
                    QualityIssue(
                        field="price",
                        code="price_out_of_bounds",
                        severity="error",
                        message=f"Price {price_val} is outside allowed bounds.",
                    )
                )
            elif reference_price is not None:
                ref = Decimal(str(reference_price))
                if ref > 0:
                    delta_ratio = float(abs(price_val - ref) / ref)
                    if delta_ratio > self.config.max_price_jump_ratio:
                        issues.append(
                            QualityIssue(
                                field="price",
                                code="price_anomaly_detected",
                                severity="error",
                                message=(
                                    f"Price {price_val} deviates by {delta_ratio:.0%} "
                                    f"from reference {ref}."
                                ),
                            )
                        )

        seller = str(record.get("seller") or "").strip().lower()
        if seller and seller in {s.lower() for s in self.config.blocked_sellers}:
            issues.append(
                QualityIssue(
                    field="seller",
                    code="blocked_seller",
                    severity="error",
                    message=f"Seller '{seller}' is on the blocked list.",
                )
            )

        url = record.get("url")
        if (
            url is not None
            and isinstance(url, str)
            and url.strip()
            and not (url.startswith("https://") or url.startswith("http://"))
        ):
            issues.append(
                QualityIssue(
                    field="url",
                    code="invalid_url_scheme",
                    severity="warning",
                    message="Product URL should use http:// or https://.",
                )
            )

        captured_at = record.get("captured_at")
        if isinstance(captured_at, datetime):
            ref_now = now or datetime.now(UTC)
            ts = captured_at if captured_at.tzinfo else captured_at.replace(tzinfo=UTC)
            if (ref_now - ts) > timedelta(hours=self.config.max_age_hours):
                issues.append(
                    QualityIssue(
                        field="captured_at",
                        code="stale_record",
                        severity="warning",
                        message=f"Record is older than {self.config.max_age_hours} hours.",
                    )
                )

        has_error = any(issue.severity == "error" for issue in issues)
        error_count = sum(1 for issue in issues if issue.severity == "error")
        warn_count = sum(1 for issue in issues if issue.severity == "warning")
        score = max(0.0, round(1.0 - (0.4 * error_count) - (0.1 * warn_count), 3))

        return QualityReport(
            record_id=record_id,
            passed=not has_error,
            issues=issues,
            score=score,
        )

    def evaluate_batch(
        self,
        records: list[dict[str, Any]],
        *,
        reference_prices: dict[str, Decimal | float] | None = None,
        now: datetime | None = None,
    ) -> BatchQualitySummary:
        """Validate a batch of records and return aggregate quality metrics."""
        refs = reference_prices or {}
        reports: list[QualityReport] = []
        passed = 0
        warnings = 0

        for rec in records:
            rec_id = str(rec.get("external_id") or rec.get("id") or "")
            report = self.evaluate_record(
                rec,
                reference_price=refs.get(rec_id),
                now=now,
            )
            reports.append(report)
            if report.passed:
                passed += 1
            if any(issue.severity == "warning" for issue in report.issues):
                warnings += 1

        total = len(records)
        failed = total - passed
        pass_rate = round(passed / total, 4) if total else 1.0
        return BatchQualitySummary(
            total_records=total,
            passed_count=passed,
            failed_count=failed,
            warning_count=warnings,
            pass_rate=pass_rate,
            reports=reports,
        )

    @staticmethod
    def _to_decimal(value: Any) -> Decimal | None:
        if value is None or isinstance(value, bool):
            return None
        try:
            return Decimal(str(value))
        except Exception:
            return None
