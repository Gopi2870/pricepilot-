"""Budget, price range, and discount constraint extraction for shopping queries."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

_RANGE_RE = re.compile(
    r"(?:between\s+)?\$?\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(k)?\s*(?:-|to|and)\s*"
    r"\$?\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(k)?",
    re.IGNORECASE,
)
_MAX_RE = re.compile(
    r"(?:under|below|max(?:imum)?|less than|up to|budget(?:\s+of)?|<=?)\s*"
    r"\$?\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(k)?",
    re.IGNORECASE,
)
_SOFT_RE = re.compile(
    r"(?:around|about|roughly|near|~)\s*\$?\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(k)?",
    re.IGNORECASE,
)
_MIN_RE = re.compile(
    r"(?:over|above|at least|minimum|min|>=?)\s*\$?\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(k)?",
    re.IGNORECASE,
)
_DISCOUNT_RE = re.compile(
    r"(\d{1,2})\s*%\s*(?:\+\s*)?(?:off|discount|savings?)",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class BudgetConstraints:
    """Structured price and discount constraints extracted from user text."""

    min_price: Decimal | None = None
    max_price: Decimal | None = None
    target_price: Decimal | None = None
    flex_max_price: Decimal | None = None
    min_discount_percent: float | None = None
    is_strict: bool = True


def _parse_amount(raw: str, k_suffix: str | None) -> Decimal:
    cleaned = raw.replace(",", "")
    value = Decimal(cleaned)
    if k_suffix:
        value = value * Decimal("1000")
    return value.quantize(Decimal("0.01"))


def extract_budget_constraints(message: str) -> BudgetConstraints:
    """Parse price ranges, upper/lower bounds, soft targets, and discount minimums."""
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    target_price: Decimal | None = None
    flex_max_price: Decimal | None = None
    is_strict = True

    range_match = _RANGE_RE.search(message)
    if range_match:
        low = _parse_amount(range_match.group(1), range_match.group(2))
        high = _parse_amount(range_match.group(3), range_match.group(4))
        min_price, max_price = (low, high) if low <= high else (high, low)
        flex_max_price = (max_price * Decimal("1.05")).quantize(Decimal("0.01"))
    else:
        max_match = _MAX_RE.search(message)
        if max_match:
            max_price = _parse_amount(max_match.group(1), max_match.group(2))
            flex_max_price = (max_price * Decimal("1.08")).quantize(Decimal("0.01"))

        soft_match = _SOFT_RE.search(message)
        if soft_match:
            target_price = _parse_amount(soft_match.group(1), soft_match.group(2))
            if max_price is None:
                max_price = (target_price * Decimal("1.10")).quantize(Decimal("0.01"))
                flex_max_price = (target_price * Decimal("1.15")).quantize(Decimal("0.01"))
                is_strict = False

        min_match = _MIN_RE.search(message)
        if min_match:
            min_price = _parse_amount(min_match.group(1), min_match.group(2))

    discount_match = _DISCOUNT_RE.search(message)
    min_discount = float(discount_match.group(1)) if discount_match else None

    return BudgetConstraints(
        min_price=min_price,
        max_price=max_price,
        target_price=target_price,
        flex_max_price=flex_max_price,
        min_discount_percent=min_discount,
        is_strict=is_strict,
    )
