"""Natural-language understanding for shopping intent, category, brand, and attribute extraction."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_INTENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "compare": ("compare", "versus", "vs", "difference between", "better than", "which one"),
    "buy_timing": ("wait", "buy now", "drop", "forecast", "timing", "when should i buy"),
    "deal_verify": ("genuine deal", "fake discount", "worth it", "good deal", "scam", "inflated"),
    "spec_check": (
        "specs",
        "specification",
        "ram",
        "storage",
        "battery",
        "refresh rate",
        "resolution",
    ),
    "follow_up": ("cheaper", "what about", "those", "them", "top two", "second one", "another"),
}

_CATEGORY_SYNONYMS: dict[str, tuple[str, ...]] = {
    "headphones": ("headphone", "headphones", "earbuds", "earphones", "anc", "airpods"),
    "laptops": ("laptop", "laptops", "notebook", "macbook", "ultrabook", "thinkpad"),
    "monitors": ("monitor", "monitors", "display", "screen", "ultrawide"),
    "smartphones": ("phone", "phones", "smartphone", "iphone", "galaxy", "pixel"),
    "tablets": ("tablet", "tablets", "ipad"),
    "gaming": ("console", "ps5", "xbox", "switch", "controller", "gaming"),
    "tvs": ("tv", "television", "oled tv", "qled"),
    "cameras": ("camera", "mirrorless", "dslr", "webcam"),
}

_BRAND_ALIASES: dict[str, str] = {
    "apple": "Apple",
    "macbook": "Apple",
    "airpods": "Apple",
    "ipad": "Apple",
    "iphone": "Apple",
    "sony": "Sony",
    "samsung": "Samsung",
    "lg": "LG",
    "dell": "Dell",
    "lenovo": "Lenovo",
    "thinkpad": "Lenovo",
    "asus": "ASUS",
    "bose": "Bose",
    "sennheiser": "Sennheiser",
    "logitech": "Logitech",
    "google": "Google",
    "pixel": "Google",
    "microsoft": "Microsoft",
    "hp": "HP",
    "acer": "Acer",
    "anker": "Anker",
}

_ATTRIBUTES: tuple[str, ...] = (
    "noise cancelling",
    "wireless",
    "bluetooth",
    "4k",
    "oled",
    "144hz",
    "240hz",
    "lightweight",
    "gaming",
    "usb-c",
    "waterproof",
    "touchscreen",
    "long battery",
)

_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "best",
        "buy",
        "can",
        "compare",
        "find",
        "for",
        "good",
        "i",
        "in",
        "is",
        "me",
        "need",
        "of",
        "on",
        "or",
        "please",
        "recommend",
        "should",
        "show",
        "the",
        "to",
        "under",
        "vs",
        "what",
        "which",
        "with",
    }
)


@dataclass(frozen=True, slots=True)
class NLUAnalysis:
    """Structured intent and entity extraction from a user's shopping message."""

    raw_query: str
    primary_intent: str
    secondary_intents: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    brands: list[str] = field(default_factory=list)
    attributes: list[str] = field(default_factory=list)
    urgency: str = "flexible"
    is_follow_up: bool = False
    keywords: list[str] = field(default_factory=list)


def analyze_shopping_message(message: str) -> NLUAnalysis:
    """Extract shopping intents, categories, brands, attributes, and urgency."""
    cleaned = message.strip()
    lowered = cleaned.lower()

    matched_intents: list[str] = []
    for intent_name, triggers in _INTENT_KEYWORDS.items():
        if any(trigger in lowered for trigger in triggers):
            matched_intents.append(intent_name)

    is_follow_up = "follow_up" in matched_intents
    non_followup = [i for i in matched_intents if i != "follow_up"]
    primary_intent = (
        non_followup[0]
        if non_followup
        else ("follow_up" if is_follow_up else "discover")
    )
    secondary = [i for i in matched_intents if i != primary_intent]

    categories: list[str] = []
    for category, synonyms in _CATEGORY_SYNONYMS.items():
        if any(re.search(rf"\b{re.escape(syn)}\b", lowered) for syn in synonyms):
            categories.append(category)

    brands: list[str] = []
    tokens = re.findall(r"[a-z0-9\-]+", lowered)
    for tok in tokens:
        canonical = _BRAND_ALIASES.get(tok)
        if canonical and canonical not in brands:
            brands.append(canonical)

    attributes = [attr for attr in _ATTRIBUTES if attr in lowered]

    if any(word in lowered for word in ("today", "right now", "urgent", "asap", "gift tonight")):
        urgency = "immediate"
    elif any(word in lowered for word in ("wait", "next month", "black friday", "soon")):
        urgency = "research"
    else:
        urgency = "flexible"

    keywords = [
        tok
        for tok in tokens
        if tok not in _STOPWORDS and not tok.isdigit() and len(tok) > 1
    ]

    return NLUAnalysis(
        raw_query=cleaned,
        primary_intent=primary_intent,
        secondary_intents=secondary,
        categories=categories,
        brands=brands,
        attributes=attributes,
        urgency=urgency,
        is_follow_up=is_follow_up,
        keywords=keywords,
    )
