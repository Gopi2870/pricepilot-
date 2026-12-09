"""Cross-store product variant matching using GTIN, MPN, and normalized title similarity."""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass(frozen=True, slots=True)
class ExistingVariantCandidate:
    """Existing canonical variant candidate for cross-store matching."""

    variant_id: str
    sku: str
    title: str
    gtin: str | None = None
    mpn: str | None = None


@dataclass(frozen=True, slots=True)
class VariantMatchResult:
    """Result of matching an incoming offer against canonical variants."""

    variant_id: str | None
    confidence: float
    match_method: str


def match_variant(
    *,
    title: str,
    sku: str,
    gtin: str | None,
    mpn: str | None,
    candidates: list[ExistingVariantCandidate],
    min_title_threshold: float = 0.82,
) -> VariantMatchResult:
    """Match an incoming offer to a canonical variant by GTIN, MPN, SKU, or title."""
    norm_gtin = gtin.strip() if gtin else None
    norm_mpn = mpn.strip().lower() if mpn else None
    norm_sku = sku.strip().lower()
    norm_title = " ".join(title.lower().split())

    for cand in candidates:
        if norm_gtin and cand.gtin and norm_gtin == cand.gtin.strip():
            return VariantMatchResult(
                variant_id=cand.variant_id, confidence=1.0, match_method="gtin"
            )

    for cand in candidates:
        if norm_mpn and cand.mpn and norm_mpn == cand.mpn.strip().lower():
            return VariantMatchResult(
                variant_id=cand.variant_id, confidence=0.96, match_method="mpn"
            )

    for cand in candidates:
        if norm_sku == cand.sku.strip().lower():
            return VariantMatchResult(
                variant_id=cand.variant_id, confidence=0.95, match_method="sku"
            )

    best_id: str | None = None
    best_score = 0.0
    for cand in candidates:
        cand_title = " ".join(cand.title.lower().split())
        score = SequenceMatcher(None, norm_title, cand_title).ratio()
        if score > best_score:
            best_score = score
            best_id = cand.variant_id

    if best_id is not None and best_score >= min_title_threshold:
        return VariantMatchResult(
            variant_id=best_id,
            confidence=round(best_score, 3),
            match_method="title_similarity",
        )

    return VariantMatchResult(variant_id=None, confidence=0.0, match_method="unmatched")
