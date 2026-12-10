"""Tests for Phase 19 PR #64: webhook signature verification and idempotency."""

import json

import pytest

from app.services.monetization.webhooks import (
    WebhookEventProcessor,
    WebhookVerificationError,
    sign_webhook_payload,
    verify_webhook_signature,
)


def test_webhook_signature_verification_and_replay_protection() -> None:
    secret = "whsec_test_secret_123"
    payload = json.dumps(
        {
            "id": "evt_101",
            "type": "checkout.session.completed",
            "data": {"user_id": "u1", "plan_tier": "pro"},
        }
    ).encode("utf-8")

    sig = sign_webhook_payload(payload, secret, timestamp=1_700_000_000)
    verified = verify_webhook_signature(
        payload, sig, secret, tolerance_seconds=300, now_timestamp=1_700_000_050
    )
    assert verified.event_id == "evt_101"
    assert verified.event_type == "checkout.session.completed"

    with pytest.raises(WebhookVerificationError):
        verify_webhook_signature(
            payload, sig, "wrong_secret", tolerance_seconds=300, now_timestamp=1_700_000_050
        )

    with pytest.raises(WebhookVerificationError):
        verify_webhook_signature(
            payload, sig, secret, tolerance_seconds=300, now_timestamp=1_700_001_000
        )


def test_webhook_event_processor_enforces_idempotency() -> None:
    secret = "whsec_test_secret_123"
    payload = json.dumps(
        {
            "id": "evt_202",
            "type": "checkout.session.completed",
            "data": {"user_id": "u2"},
        }
    ).encode("utf-8")
    sig = sign_webhook_payload(payload, secret, timestamp=1_700_000_000)
    event = verify_webhook_signature(payload, sig, secret, now_timestamp=1_700_000_010)

    processor = WebhookEventProcessor()
    processor.register_handler(
        "checkout.session.completed",
        lambda e: f"activated:{e.data['user_id']}",
    )

    processed_1, msg_1 = processor.process(event)
    processed_2, msg_2 = processor.process(event)
    assert processed_1 is True
    assert msg_1 == "activated:u2"
    assert processed_2 is False
    assert "Duplicate" in msg_2
