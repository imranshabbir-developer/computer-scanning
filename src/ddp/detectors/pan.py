from __future__ import annotations

import re
from dataclasses import dataclass

PAN_PATTERN = re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b")

# 4th character encodes entity type for individual/company/etc.
_VALID_ENTITY = set("ABCFGHLJPT")


@dataclass(frozen=True, slots=True)
class PanMatch:
    value: str
    validation_status: str  # candidate | validated | unverified


def detect_pan(text: str) -> list[PanMatch]:
    results: list[PanMatch] = []
    seen: set[str] = set()
    for match in PAN_PATTERN.finditer(text.upper()):
        value = match.group(1)
        if value in seen:
            continue
        seen.add(value)
        status = "validated" if _is_structurally_valid(value) else "candidate"
        results.append(PanMatch(value=value, validation_status=status))
    return results


def _is_structurally_valid(value: str) -> bool:
    if len(value) != 10:
        return False
    if value[3] not in _VALID_ENTITY:
        return False
    # Reject obviously synthetic filler patterns unless clearly letter/digit mix.
    if value[:5] == "AAAAA" or value[5:9] == "0000":
        return False
    return True
