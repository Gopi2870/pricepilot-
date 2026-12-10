"""Payment webhook HMAC-SHA256 signature verification and idempotent event dispatch."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from collections.abc import Callable
from dataclasses import dataclass


class WebhookVerificationError(Exception):
    """Raised when a payment webhook signature or payload fails validation."""


@dataclass(frozen=True, slots=True)
class VerifiedWebhookEvent:
    """Parsed and cryptographically verified webhook event."""

    event_id: str
    event_type: str
    data: dict[str, object]
    timestamp: int


def sign_webhook_payload(
    payload: bytes,
    secret: str,
    *,
    timestamp: int | None = None,
) -> str:
    """Create a Stripe-compatible `t=...,v1=...` HMAC-SHA256 signature header."""
    ts = int(time.time()) if timestamp is None else timestamp
    signed_payload = f"{ts}.".encode() + payload
    digest = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return f"t={ts},v1={digest}"


def verify_webhook_signature(
    payload: bytes,
    signature_header: str,
    secret: str,
    *,
    tolerance_seconds: int = 300,
    now_timestamp: int | None = None,
) -> VerifiedWebhookEvent:
    """Verify HMAC-SHA256 webhook signature, replay window, and JSON structure."""
    if not signature_header or not secret:
        raise WebhookVerificationError("Missing webhook signature or secret.")

    parts: dict[str, str] = {}
    for item in signature_header.split(","):
        if "=" in item:
            k, v = item.strip().split("=", 1)
            parts[k] = v

    if "t" not in parts or "v1" not in parts:
        raise WebhookVerificationError("Malformed webhook signature header.")

    try:
        ts = int(parts["t"])
    except ValueError as exc:
        raise WebhookVerificationError("Invalid webhook timestamp.") from exc

    now = int(time.time()) if now_timestamp is None else now_timestamp
    if abs(now - ts) > tolerance_seconds:
        raise WebhookVerificationError("Webhook timestamp outside replay tolerance window.")

    signed_payload = f"{ts}.".encode() + payload
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, parts["v1"]):
        raise WebhookVerificationError("Invalid webhook signature.")

    try:
        parsed = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise WebhookVerificationError("Invalid webhook JSON payload.") from exc

    event_id = str(parsed.get("id") or "")
    event_type = str(parsed.get("type") or "")
    data = parsed.get("data")
    if not event_id or not event_type or not isinstance(data, dict):
        raise WebhookVerificationError("Webhook payload missing id, type, or data object.")

    return VerifiedWebhookEvent(
        event_id=event_id,
        event_type=event_type,
        data=data,
        timestamp=ts,
    )


WebhookHandler = Callable[[VerifiedWebhookEvent], str]


class WebhookEventProcessor:
    """Idempotent dispatcher for verified payment webhook events."""

    def __init__(self) -> None:
        self._processed_ids: set[str] = set()
        self._handlers: dict[str, WebhookHandler] = {}

    def register_handler(self, event_type: str, handler: WebhookHandler) -> None:
        """Register a handler callback for a specific event_type."""
        self._handlers[event_type] = handler

    def process(self, event: VerifiedWebhookEvent) -> tuple[bool, str]:
        """Process event once; returns (processed_now, status_message)."""
        if event.event_id in self._processed_ids:
            return False, f"Duplicate event {event.event_id} ignored."

        self._processed_ids.add(event.event_id)
        handler = self._handlers.get(event.event_type)
        if handler is None:
            return True, f"Unhandled event type {event.event_type} acknowledged."
        return True, handler(event)
