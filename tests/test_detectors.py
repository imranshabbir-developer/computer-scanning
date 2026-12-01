from ddp.core.security import mask_aadhaar, mask_pan
from ddp.detectors.aadhaar import detect_aadhaar
from ddp.detectors.engine import detect_sensitive_data
from ddp.detectors.pan import detect_pan


def test_pan_positive_and_masking():
    matches = detect_pan("Employee pan ABCPD1234E on file")
    assert len(matches) == 1
    assert matches[0].value == "ABCPD1234E"
    assert matches[0].validation_status == "validated"
    assert mask_pan(matches[0].value) == "ABCPD****E"


def test_pan_negative():
    assert detect_pan("no identifiers here 12345") == []


def test_aadhaar_verhoeff_and_masking():
    # UIDAI test number
    matches = detect_aadhaar("id 9999 9999 0019 end")
    assert len(matches) == 1
    assert matches[0].value == "999999990019"
    assert matches[0].validation_status == "validated"
    assert mask_aadhaar(matches[0].value) == "**** **** 0019"


def test_aadhaar_invalid_checksum_is_candidate():
    matches = detect_aadhaar("id 2345-6789-0128 end")
    assert len(matches) == 1
    assert matches[0].validation_status == "candidate"


def test_aadhaar_rejects_starting_with_0_or_1():
    assert detect_aadhaar("111122223333") == []
    assert detect_aadhaar("011122223333") == []


def test_engine_never_returns_raw_values():
    hits = detect_sensitive_data("PAN ABCPD1234E and 999999990019")
    blob = " ".join(f"{h.masked_evidence} {h.detector_type}" for h in hits)
    assert "ABCPD1234E" not in blob
    assert "999999990019" not in blob
    assert "ABCPD****E" in blob
