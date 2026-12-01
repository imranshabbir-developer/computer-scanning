from __future__ import annotations

import re
from dataclasses import dataclass

from ddp.detectors.verhoeff import verhoeff_validate

AADHAAR_PATTERN = re.compile(r"(?<!\d)((?:\d{4}[\s-]?){2}\d{4})(?!\d)")


@dataclass(frozen=True, slots=True)
class AadhaarMatch:
    value: str  # digits only
    validation_status: str  # candidate | validated | unverified


def detect_aadhaar(text: str) -> list[AadhaarMatch]:
    results: list[AadhaarMatch] = []
    seen: set[str] = set()
    for match in AADHAAR_PATTERN.finditer(text):
        digits = re.sub(r"\D", "", match.group(1))
        if len(digits) != 12 or digits in seen:
            continue
        # Aadhaar does not start with 0 or 1.
        if digits[0] in {"0", "1"}:
            continue
        seen.add(digits)
        if verhoeff_validate(digits):
            status = "validated"
        else:
            status = "candidate"
        results.append(AadhaarMatch(value=digits, validation_status=status))
    return results
