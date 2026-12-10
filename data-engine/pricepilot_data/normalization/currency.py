"""Multi-currency parsing, exchange-rate conversion, and landed-price normalization."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

DEFAULT_RATES_TO_USD: dict[str, Decimal] = {
    "USD": Decimal("1.0000"),
    "EUR": Decimal("1.0850"),
    "GBP": Decimal("1.2700"),
    "INR": Decimal("0.0119"),
    "CAD": Decimal("0.7350"),
    "AUD": Decimal("0.6550"),
    "JPY": Decimal("0.0066"),
}

SYMBOL_TO_CURRENCY: dict[str, str] = {
    "$": "USD",
    "US$": "USD",
    "€": "EUR",
    "£": "GBP",
    "₹": "INR",
    "CA$": "CAD",
    "C$": "CAD",
    "A$": "AUD",
    "AU$": "AUD",
    "¥": "JPY",
}

ZERO_DECIMAL_CURRENCIES: set[str] = {"JPY", "KRW", "VND"}


@dataclass(frozen=True)
class ExchangeRateQuote:
    """Single exchange rate quote relative to a base currency."""

    source_currency: str
    target_currency: str
    rate: Decimal
    quoted_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    source: str = "reference_table"


@dataclass(frozen=True)
class NormalizedMonetaryAmount:
    """Normalized monetary value in both original and target currencies."""

    original_amount: Decimal
    original_currency: str
    normalized_amount: Decimal
    target_currency: str
    exchange_rate: Decimal
    shipping_amount: Decimal = Decimal("0.00")
    tax_amount: Decimal = Decimal("0.00")
    landed_amount: Decimal = Decimal("0.00")
    rate_stale: bool = False


class CurrencyParseError(ValueError):
    """Raised when a raw price string or currency code cannot be parsed."""


class CurrencyNormalizer:
    """Parses locale-formatted prices and converts them to a target currency."""

    def __init__(
        self,
        *,
        base_currency: str = "USD",
        rates_to_usd: dict[str, Decimal] | None = None,
        rates_updated_at: datetime | None = None,
        max_rate_age: timedelta = timedelta(hours=24),
    ) -> None:
        self.base_currency = base_currency.upper().strip()
        self.rates_to_usd: dict[str, Decimal] = {
            k.upper(): Decimal(str(v))
            for k, v in (rates_to_usd or DEFAULT_RATES_TO_USD).items()
        }
        self.rates_updated_at = rates_updated_at or datetime.now(UTC)
        self.max_rate_age = max_rate_age

    def set_rate(self, currency: str, rate_to_usd: Decimal | float | str) -> None:
        """Register or update an exchange rate relative to USD."""
        code = currency.upper().strip()
        rate = Decimal(str(rate_to_usd))
        if rate <= 0:
            raise ValueError(f"Exchange rate for {code} must be positive")
        self.rates_to_usd[code] = rate
        self.rates_updated_at = datetime.now(UTC)

    def parse_price(
        self,
        raw_value: str | int | float | Decimal,
        default_currency: str | None = None,
    ) -> tuple[Decimal, str]:
        """Extract numeric amount and ISO-4217 currency code from a raw price."""
        fallback = (default_currency or self.base_currency).upper().strip()
        if isinstance(raw_value, Decimal):
            return raw_value, fallback
        if isinstance(raw_value, (int, float)):
            return Decimal(str(raw_value)), fallback

        text = raw_value.strip()
        if not text:
            raise CurrencyParseError("Empty price string")

        detected_currency = self._detect_currency(text) or fallback
        numeric_part = re.sub(r"[^\d.,\-]", "", text)
        if not numeric_part or numeric_part in {"-", ".", ","}:
            raise CurrencyParseError(f"No numeric value found in {raw_value!r}")

        parsed_number = self._parse_locale_number(numeric_part)
        return parsed_number, detected_currency

    def _detect_currency(self, text: str) -> str | None:
        upper = text.upper()
        code_match = re.search(r"\b([A-Z]{3})\b", upper)
        if code_match and code_match.group(1) in self.rates_to_usd:
            return code_match.group(1)

        for symbol in sorted(SYMBOL_TO_CURRENCY, key=len, reverse=True):
            if symbol in text:
                return SYMBOL_TO_CURRENCY[symbol]
        return None

    @staticmethod
    def _parse_locale_number(numeric: str) -> Decimal:
        sign = ""
        if numeric.startswith("-"):
            sign = "-"
            numeric = numeric[1:]

        if "," in numeric and "." in numeric:
            if numeric.rfind(",") > numeric.rfind("."):
                # European format: 1.299,99
                cleaned = numeric.replace(".", "").replace(",", ".")
            else:
                # US/Indian format: 1,299.99 or 1,29,999.00
                cleaned = numeric.replace(",", "")
        elif "," in numeric:
            parts = numeric.split(",")
            if len(parts) == 2 and len(parts[1]) in {1, 2}:
                cleaned = f"{parts[0]}.{parts[1]}"
            else:
                cleaned = numeric.replace(",", "")
        else:
            cleaned = numeric

        try:
            return Decimal(f"{sign}{cleaned}")
        except Exception as exc:
            raise CurrencyParseError(f"Invalid numeric price format: {numeric!r}") from exc

    def get_exchange_rate(self, source_currency: str, target_currency: str) -> ExchangeRateQuote:
        """Compute cross-rate from source_currency to target_currency via USD."""
        src = source_currency.upper().strip()
        dst = target_currency.upper().strip()
        if src not in self.rates_to_usd:
            raise CurrencyParseError(f"Unsupported source currency: {src}")
        if dst not in self.rates_to_usd:
            raise CurrencyParseError(f"Unsupported target currency: {dst}")

        if src == dst:
            rate = Decimal("1.000000")
        else:
            rate = (self.rates_to_usd[src] / self.rates_to_usd[dst]).quantize(
                Decimal("0.000001"),
                rounding=ROUND_HALF_UP,
            )
        return ExchangeRateQuote(
            source_currency=src,
            target_currency=dst,
            rate=rate,
            quoted_at=self.rates_updated_at,
        )

    def normalize(
        self,
        raw_price: str | int | float | Decimal,
        *,
        source_currency: str | None = None,
        target_currency: str | None = None,
        shipping: str | int | float | Decimal = Decimal("0"),
        tax: str | int | float | Decimal = Decimal("0"),
        now: datetime | None = None,
    ) -> NormalizedMonetaryAmount:
        """Parse and convert base price, shipping, and tax into the target currency."""
        target = (target_currency or self.base_currency).upper().strip()
        amount, detected = self.parse_price(raw_price, default_currency=source_currency)
        ship_amount, ship_curr = self.parse_price(shipping, default_currency=detected)
        tax_amount, tax_curr = self.parse_price(tax, default_currency=detected)

        quote = self.get_exchange_rate(detected, target)
        ship_quote = self.get_exchange_rate(ship_curr, target)
        tax_quote = self.get_exchange_rate(tax_curr, target)

        norm_base = self._quantize(amount * quote.rate, target)
        norm_ship = self._quantize(ship_amount * ship_quote.rate, target)
        norm_tax = self._quantize(tax_amount * tax_quote.rate, target)
        landed = self._quantize(norm_base + norm_ship + norm_tax, target)

        ref_now = now or datetime.now(UTC)
        stale = (ref_now - self.rates_updated_at) > self.max_rate_age

        return NormalizedMonetaryAmount(
            original_amount=amount,
            original_currency=detected,
            normalized_amount=norm_base,
            target_currency=target,
            exchange_rate=quote.rate,
            shipping_amount=norm_ship,
            tax_amount=norm_tax,
            landed_amount=landed,
            rate_stale=stale,
        )

    @staticmethod
    def _quantize(value: Decimal, currency: str) -> Decimal:
        quantum = Decimal("1") if currency in ZERO_DECIMAL_CURRENCIES else Decimal("0.01")
        return value.quantize(quantum, rounding=ROUND_HALF_UP)
