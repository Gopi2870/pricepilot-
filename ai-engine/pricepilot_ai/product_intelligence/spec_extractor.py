"""Structured technical specification extraction from unstructured retail text."""

from __future__ import annotations

import re

_RESOLUTION_MAP: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:4k|uhd|3840\s*x\s*2160)\b", re.IGNORECASE), "3840x2160 (4K)"),
    (re.compile(r"\b(?:qhd|1440p|2560\s*x\s*1440)\b", re.IGNORECASE), "2560x1440 (QHD)"),
    (re.compile(r"\b(?:fhd|1080p|1920\s*x\s*1080)\b", re.IGNORECASE), "1920x1080 (FHD)"),
)

_BATTERY_RE = re.compile(r"\b(\d{1,3})\s*(?:-?\s*hour|hr|h)\s*(?:battery)?\b", re.IGNORECASE)
_BLUETOOTH_RE = re.compile(r"\bbluetooth\s*(\d\.\d)\b", re.IGNORECASE)
_USB_PD_RE = re.compile(r"\b(\d{2,3})\s*w\s*(?:usb-c|pd|power delivery)\b", re.IGNORECASE)
_REFRESH_RE = re.compile(r"\b(\d{2,3})\s*hz\b", re.IGNORECASE)
_WIFI_RE = re.compile(r"\bwi-?fi\s*(6e|7|6|5)\b", re.IGNORECASE)
_RAM_RE = re.compile(
    r"\b(4|8|12|16|24|32|64)\s*gb\s*(?:ram|unified memory|memory)\b", re.IGNORECASE
)
_SSD_RE = re.compile(
    r"\b(128|256|512)\s*gb\s*(?:ssd|nvme|storage)?\b|\b(1|2|4)\s*tb\s*(?:ssd|nvme)?\b",
    re.IGNORECASE,
)


def extract_specifications(
    *,
    title: str,
    description: str | None = None,
    existing_specs: dict[str, object] | None = None,
) -> dict[str, object]:
    """Extract normalized technical specifications and merge with existing specs."""
    combined = f"{title} {description or ''}".strip()
    extracted: dict[str, object] = {}

    for pattern, label in _RESOLUTION_MAP:
        if pattern.search(combined):
            extracted["resolution"] = label
            break

    if ram_m := _RAM_RE.search(combined):
        extracted["ram_gb"] = int(ram_m.group(1))

    if ssd_m := _SSD_RE.search(combined):
        if ssd_m.group(1):
            extracted["storage_gb"] = int(ssd_m.group(1))
        elif ssd_m.group(2):
            extracted["storage_gb"] = int(ssd_m.group(2)) * 1024

    if hz_m := _REFRESH_RE.search(combined):
        extracted["refresh_rate_hz"] = int(hz_m.group(1))

    if bat_m := _BATTERY_RE.search(combined):
        extracted["battery_hours"] = int(bat_m.group(1))

    if bt_m := _BLUETOOTH_RE.search(combined):
        extracted["bluetooth"] = bt_m.group(1)

    if pd_m := _USB_PD_RE.search(combined):
        extracted["usb_c_pd_watts"] = int(pd_m.group(1))

    if wifi_m := _WIFI_RE.search(combined):
        extracted["wifi"] = f"Wi-Fi {wifi_m.group(1).upper()}"

    if re.search(r"\b(?:noise[- ]cancel(?:ing|lation)|anc)\b", combined, re.IGNORECASE):
        extracted["anc"] = True

    merged: dict[str, object] = dict(extracted)
    if existing_specs:
        merged.update(existing_specs)
    return merged
