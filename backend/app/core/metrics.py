"""Lightweight Prometheus-format metrics collector for PricePilot."""

from __future__ import annotations

from collections import defaultdict
from threading import Lock


class MetricsRegistry:
    """Thread-safe in-process HTTP request counter and latency tracker."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._request_counts: dict[tuple[str, str, int], int] = defaultdict(int)
        self._total_duration_ms: dict[str, float] = defaultdict(float)
        self._total_by_path: dict[str, int] = defaultdict(int)

    def record_request(self, method: str, path: str, status_code: int, duration_ms: float) -> None:
        with self._lock:
            self._request_counts[(method, path, status_code)] += 1
            self._total_duration_ms[path] += duration_ms
            self._total_by_path[path] += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP pricepilot_http_requests_total Total HTTP requests processed",
            "# TYPE pricepilot_http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status_code), count in sorted(self._request_counts.items()):
                lines.append(
                    f'pricepilot_http_requests_total{{method="{method}",'
                    f'path="{path}",status="{status_code}"}} {count}'
                )
            lines.append(
                "# HELP pricepilot_http_request_duration_ms_avg Average request latency in ms"
            )
            lines.append("# TYPE pricepilot_http_request_duration_ms_avg gauge")
            for path, total_ms in sorted(self._total_duration_ms.items()):
                count = max(1, self._total_by_path[path])
                lines.append(
                    f'pricepilot_http_request_duration_ms_avg{{path="{path}"}} '
                    f"{total_ms / count:.3f}"
                )
        return "\n".join(lines) + "\n"


metrics_registry = MetricsRegistry()
