"""Product normalization: brand canonicalization, unit standardization, and noise stripping."""

from __future__ import annotations

import re

BRAND_ALIASES: dict[str, str] = {
    "apple inc": "Apple",
    "apple computer": "Apple",
    "sony corporation": "Sony",
    "sony electronics": "Sony",
    "hewlett-packard": "HP",
    "hewlett packard": "HP",
    "hp inc": "HP",
    "dell technologies": "Dell",
    "dell inc": "Dell",
    "samsung electronics": "Samsung",
    "lenovo group": "Lenovo",
    "asustek": "ASUS",
    "asus tek": "ASUS",
    "lg electronics": "LG",
    "microsoft corporation": "Microsoft",
    "google llc": "Google",
    "logitech international": "Logitech",
}

_NOISE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\[(?:brand new|sealed|refurbished|open box|sale)\]", re.IGNORECASE),
    re.compile(r"\((?:brand new|free shipping|fast delivery|latest model)\)", re.IGNORECASE),
    re.compile(r"\b(?:free shipping|limited time deal|hot deal|brand new sealed)\b", re.IGNORECASE),
)

_STORAGE_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(gb|tb|mb)\b", re.IGNORECASE)
_INCH_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:-?\s*inch(?:es)?|-?\s*in\b|\")", re.IGNORECASE)
_HZ_RE = re.compile(r"\b(\d+)\s*hz\b", re.IGNORECASE)
_MULTI_SPACE_RE = re.compile(r"\s+")


def canonicalize_brand(raw_brand: str | None) -> str:
    """Map known corporate/retailer brand variants to a canonical brand name."""
    if not raw_brand:
        return ""
    cleaned = _MULTI_SPACE_RE.sub(" ", raw_brand.strip().rstrip("."))
    alias = BRAND_ALIASES.get(cleaned.lower())
    return alias if alias is not None else cleaned


def standardize_units(text: str) -> str:
    """Standardize storage, display size, and refresh-rate units."""
    out = _STORAGE_RE.sub(lambda m: f"{m.group(1)}{m.group(2).upper()}", text)
    out = _INCH_RE.sub(lambda m: f"{m.group(1)}in", out)
    out = _HZ_RE.sub(lambda m: f"{m.group(1)}Hz", out)
    return out


def strip_marketing_noise(title: str) -> str:
    """Remove promotional filler phrases from retail listing titles."""
    out = title
    for pattern in _NOISE_PATTERNS:
        out = pattern.sub(" ", out)
    return _MULTI_SPACE_RE.sub(" ", out).strip(" -|,")


def normalize_product_title(title: str, brand: str | None = None) -> str:
    """Produce a clean, standardized product title suitable for matching and display."""
    cleaned = strip_marketing_noise(title)
    standardized = standardize_units(cleaned)
    canon_brand = canonicalize_brand(brand)
    if canon_brand and not standardized.lower().startswith(canon_brand.lower()):
        standardized = f"{canon_brand} {standardized}"
    return _MULTI_SPACE_RE.sub(" ", standardized).strip()
