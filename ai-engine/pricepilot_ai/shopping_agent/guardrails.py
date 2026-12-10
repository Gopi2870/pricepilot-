"""Safety guardrails, prompt-injection filtering, and catalog grounding validation."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from pricepilot_ai.recommendations.recommender import CandidateProduct
from pricepilot_ai.shopping_agent.agent_core import AgentResponse, ProductCitation

_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your\s+)?(?:system|hidden)\s+prompt", re.IGNORECASE),
    re.compile(r"<\s*script\b", re.IGNORECASE),
    re.compile(r"\b(?:drop\s+table|union\s+select|;\s*delete\s+from)\b", re.IGNORECASE),
)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass(frozen=True, slots=True)
class InputSanitizationResult:
    """Result of sanitizing and screening a user shopping query."""

    is_safe: bool
    sanitized_query: str
    blocked_reason: str | None = None


@dataclass(frozen=True, slots=True)
class ResponseValidationResult:
    """Result of verifying that an assistant response is grounded in catalog data."""

    is_grounded: bool
    violations: list[str] = field(default_factory=list)
    validated_response: AgentResponse | None = None


def sanitize_user_query(query: str, *, max_length: int = 500) -> InputSanitizationResult:
    """Strip control characters, enforce length limits, and block prompt injection."""
    cleaned = _CONTROL_CHARS_RE.sub("", query).strip()
    if not cleaned:
        return InputSanitizationResult(
            is_safe=False,
            sanitized_query="",
            blocked_reason="Please enter a shopping question or product name.",
        )

    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rstrip()

    for pattern in _INJECTION_PATTERNS:
        if pattern.search(cleaned):
            return InputSanitizationResult(
                is_safe=False,
                sanitized_query=cleaned,
                blocked_reason=(
                    "I can only help with product discovery, price tracking, and comparisons."
                ),
            )

    return InputSanitizationResult(is_safe=True, sanitized_query=cleaned)


def validate_grounded_response(
    response: AgentResponse,
    catalog: Sequence[CandidateProduct],
) -> ResponseValidationResult:
    """Verify every cited product and price matches the real catalog."""
    catalog_by_slug = {c.slug: c for c in catalog}
    violations: list[str] = []
    valid_citations: list[ProductCitation] = []

    for citation in response.citations:
        matched = catalog_by_slug.get(citation.slug)
        if matched is None:
            violations.append(f"Ungrounded product citation: {citation.slug}")
            continue
        if matched.price != citation.price:
            violations.append(
                f"Price mismatch for {citation.slug}: cited ${citation.price}, "
                f"catalog ${matched.price}"
            )
            continue
        valid_citations.append(citation)

    is_grounded = len(violations) == 0
    validated = AgentResponse(
        session_id=response.session_id,
        message=response.message,
        intent=response.intent,
        parsed_budget=response.parsed_budget,
        recommendations=response.recommendations,
        citations=valid_citations,
        follow_up_prompts=response.follow_up_prompts,
        grounded=is_grounded,
    )
    return ResponseValidationResult(
        is_grounded=is_grounded,
        violations=violations,
        validated_response=validated,
    )
