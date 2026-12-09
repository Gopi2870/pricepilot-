"""Variant attribute extraction and multi-attribute compatibility scoring."""

from __future__ import annotations

import re
from dataclasses import dataclass

_COLOR_ALIASES: dict[str, str] = {
    "midnight black": "black",
    "obsidian": "black",
    "graphite": "gray",
    "space gray": "gray",
    "space grey": "gray",
    "silver": "silver",
    "starlight": "silver",
    "black": "black",
    "white": "white",
    "blue": "blue",
    "midnight": "black",
    "red": "red",
    "green": "green",
}

_RAM_RE = re.compile(r"\b(4|8|12|16|24|32|64)\s*gb\s*(?:ram|memory)\b", re.IGNORECASE)
_STORAGE_RE = re.compile(r"\b(64|128|256|512)\s*gb\b|\b(1|2|4)\s*tb\b", re.IGNORECASE)
_SIZE_RE = re.compile(r"\b(\d{2}(?:\.\d)?)\s*(?:-?\s*inch|in\b|\")", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class VariantCompatibility:
    """Compatibility verdict between two product variants."""

    is_compatible: bool
    confidence: float
    mismatched_attributes: tuple[str, ...]


def extract_variant_attributes(text: str) -> dict[str, str]:
    """Extract normalized color, RAM, storage, and screen size from a variant title."""
    attrs: dict[str, str] = {}
    lowered = text.lower()

    for phrase, canonical in _COLOR_ALIASES.items():
        if re.search(rf"\b{re.escape(phrase)}\b", lowered):
            attrs["color"] = canonical
            break

    ram_match = _RAM_RE.search(text)
    if ram_match:
        attrs["ram"] = f"{ram_match.group(1)}GB"

    storage_match = _STORAGE_RE.search(text)
    if storage_match:
        if storage_match.group(1):
            attrs["storage"] = f"{storage_match.group(1)}GB"
        elif storage_match.group(2):
            attrs["storage"] = f"{storage_match.group(2)}TB"

    size_match = _SIZE_RE.search(text)
    if size_match:
        attrs["size"] = f"{size_match.group(1)}in"

    return attrs


def score_variant_compatibility(
    attrs_a: dict[str, object],
    attrs_b: dict[str, object],
) -> VariantCompatibility:
    """Check whether two variant attribute dicts describe the exact same variant."""
    norm_a = {str(k).lower(): str(v).strip().lower() for k, v in attrs_a.items() if v is not None}
    norm_b = {str(k).lower(): str(v).strip().lower() for k, v in attrs_b.items() if v is not None}

    shared_keys = set(norm_a.keys()) & set(norm_b.keys())
    if not shared_keys:
        return VariantCompatibility(is_compatible=True, confidence=0.6, mismatched_attributes=())

    mismatches = tuple(sorted(k for k in shared_keys if norm_a[k] != norm_b[k]))
    if mismatches:
        return VariantCompatibility(
            is_compatible=False,
            confidence=0.1,
            mismatched_attributes=mismatches,
        )

    confidence = min(1.0, 0.75 + 0.08 * len(shared_keys))
    return VariantCompatibility(
        is_compatible=True,
        confidence=round(confidence, 3),
        mismatched_attributes=(),
    )
