from __future__ import annotations

from dataclasses import dataclass

from ddp.core.security import mask_aadhaar, mask_pan
from ddp.detectors.aadhaar import detect_aadhaar
from ddp.detectors.pan import detect_pan


@dataclass(frozen=True, slots=True)
class DetectionHit:
    detector_type: str
    match_count: int
    validation_status: str
    masked_evidence: str


def detect_sensitive_data(text: str) -> list[DetectionHit]:
    """Run detectors and return aggregated, masked findings. Raw values never leave this function."""
    hits: list[DetectionHit] = []

    pan_matches = detect_pan(text)
    if pan_matches:
        # Prefer strongest validation label among hits; evidence is first masked value.
        status = _best_status(m.validation_status for m in pan_matches)
        hits.append(
            DetectionHit(
                detector_type="PAN",
                match_count=len(pan_matches),
                validation_status=status,
                masked_evidence=mask_pan(pan_matches[0].value),
            )
        )

    aadhaar_matches = detect_aadhaar(text)
    if aadhaar_matches:
        status = _best_status(m.validation_status for m in aadhaar_matches)
        hits.append(
            DetectionHit(
                detector_type="AADHAAR",
                match_count=len(aadhaar_matches),
                validation_status=status,
                masked_evidence=mask_aadhaar(aadhaar_matches[0].value),
            )
        )

    return hits


def _best_status(statuses) -> str:
    order = {"validated": 3, "unverified": 2, "candidate": 1}
    return max(statuses, key=lambda s: order.get(s, 0))
