"""Affiliate link management, open-redirect prevention, and link signing."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import uuid
from dataclasses import dataclass
from urllib.parse import urlparse

from app.services.monetization.affiliate_providers import build_default_affiliate_registry


class UnsafeRedirectError(Exception):
    """Raised when an affiliate destination URL fails security validation."""


@dataclass(frozen=True, slots=True)
class ManagedAffiliateLink:
    """Validated, partner-tagged, and HMAC-signed outbound affiliate link."""

    tracking_code: str
    outbound_url: str
    network_key: str
    domain: str
    signature: str


def validate_merchant_url(
    raw_url: str,
    *,
    allowed_domains: set[str] | None = None,
) -> tuple[str, str]:
    """Validate that raw_url is a safe HTTPS/HTTP merchant URL and return (url, domain)."""
    parsed = urlparse(raw_url.strip())
    if parsed.scheme.lower() not in {"http", "https"}:
        raise UnsafeRedirectError(f"Blocked unsafe URL scheme: {parsed.scheme!r}")

    hostname = (parsed.hostname or "").lower()
    if not hostname:
        raise UnsafeRedirectError("Merchant URL is missing a valid hostname.")

    if hostname in {"localhost", "localhost.localdomain"}:
        raise UnsafeRedirectError("Localhost redirect targets are not allowed.")

    try:
        ip_obj = ipaddress.ip_address(hostname)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local:
            raise UnsafeRedirectError("Private IP redirect targets are not allowed.")
    except ValueError:
        pass  # Regular domain name

    if allowed_domains is not None:
        normalized_allowed = {d.lower() for d in allowed_domains}
        if not any(
            hostname == domain or hostname.endswith(f".{domain}")
            for domain in normalized_allowed
        ):
            raise UnsafeRedirectError(f"Domain '{hostname}' is not in the allowed merchant list.")

    return raw_url.strip(), hostname


def _sign_link(tracking_code: str, outbound_url: str, secret: str) -> str:
    payload = f"{tracking_code}|{outbound_url}".encode()
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()[:32]


def create_managed_affiliate_link(
    raw_url: str,
    *,
    network_key: str = "simulated",
    tracking_code: str | None = None,
    signing_secret: str = "pp-link-dev-secret",
    allowed_domains: set[str] | None = None,
) -> ManagedAffiliateLink:
    """Validate destination URL, apply affiliate network tags, and sign the outbound link."""
    safe_url, domain = validate_merchant_url(raw_url, allowed_domains=allowed_domains)
    code = tracking_code or f"pp_{uuid.uuid4().hex[:14]}"
    registry = build_default_affiliate_registry()
    adapter = registry.get(network_key.lower(), registry["simulated"])
    tagged = adapter.build_tagged_url(safe_url, tracking_code=code)
    sig = _sign_link(code, tagged.destination_url, signing_secret)
    return ManagedAffiliateLink(
        tracking_code=code,
        outbound_url=tagged.destination_url,
        network_key=tagged.network_key,
        domain=domain,
        signature=sig,
    )


def verify_managed_link_signature(
    tracking_code: str,
    outbound_url: str,
    signature: str,
    *,
    signing_secret: str = "pp-link-dev-secret",
) -> bool:
    """Verify an outbound affiliate link signature using constant-time comparison."""
    expected = _sign_link(tracking_code, outbound_url, signing_secret)
    return hmac.compare_digest(expected, signature)
