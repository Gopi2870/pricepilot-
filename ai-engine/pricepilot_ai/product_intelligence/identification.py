"""Product identification: GTIN/UPC/EAN check-digit validation and model extraction."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

_DIGITS_ONLY_RE = re.compile(r"\D+")
_ASIN_RE = re.compile(r"\b(B0[A-Z0-9]{8})\b")
_MODEL_RE = re.compile(r"\b([A-Z]{1,5}[-]?[0-9]{2,5}[A-Z0-9-]{0,6})\b")


@dataclass(frozen=True, slots=True)
class ProductIdentity:
    """Extracted canonical identifiers and fingerprint for a retail product."""

    gtin: str | None
    gtin_valid: bool
    asin: str | None
    model_numbers: tuple[str, ...]
    fingerprint: str


def validate_gtin(raw_gtin: str | None) -> tuple[str | None, bool]:
    """Normalize and verify GTIN-8, GTIN-12 (UPC), GTIN-13 (EAN), or GTIN-14 check digit."""
    if not raw_gtin:
        return None, False
    digits = _DIGITS_ONLY_RE.sub("", raw_gtin)
    if len(digits) not in {8, 12, 13, 14}:
        return digits or None, False

    body = digits[:-1]
    check_digit = int(digits[-1])
    total = 0
    for idx, ch in enumerate(reversed(body)):
        weight = 3 if idx % 2 == 0 else 1
        total += int(ch) * weight
    expected = (10 - (total % 10)) % 10
    return digits, check_digit == expected


def extract_asin(text: str) -> str | None:
    """Extract an Amazon ASIN (B0XXXXXXXX) if present in a URL or title."""
    match = _ASIN_RE.search(text.upper())
    return match.group(1) if match else None


def extract_model_numbers(title: str) -> tuple[str, ...]:
    """Extract likely manufacturer model numbers (e.g., WH-1000XM5, U2723QE, RTX-4070)."""
    candidates = _MODEL_RE.findall(title.upper())
    filtered = [
        c
        for c in candidates
        if any(ch.isalpha() for ch in c)
        and any(ch.isdigit() for ch in c)
        and len(c) >= 4
        and not c.endswith(("GB", "TB", "HZ", "MM", "CM", "KG", "LB"))
    ]
    seen: list[str] = []
    for item in filtered:
        if item not in seen:
            seen.append(item)
    return tuple(seen)


def identify_product(
    *,
    title: str,
    brand: str | None = None,
    gtin: str | None = None,
    url: str | None = None,
) -> ProductIdentity:
    """Build a structured ProductIdentity with a deterministic canonical fingerprint."""
    norm_gtin, gtin_valid = validate_gtin(gtin)
    asin = extract_asin(f"{title} {url or ''}")
    models = extract_model_numbers(title)

    if norm_gtin and gtin_valid:
        key = f"gtin:{norm_gtin}"
    elif models:
        brand_part = (brand or "").strip().lower()
        key = f"model:{brand_part}:{models[0]}"
    elif asin:
        key = f"asin:{asin}"
    else:
        normalized = " ".join(title.lower().split())
        key = f"title:{(brand or '').strip().lower()}:{normalized}"

    fingerprint = hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
    return ProductIdentity(
        gtin=norm_gtin,
        gtin_valid=gtin_valid,
        asin=asin,
        model_numbers=models,
        fingerprint=fingerprint,
    )
