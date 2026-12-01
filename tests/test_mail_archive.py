from pathlib import Path

from ddp.detectors.engine import detect_sensitive_data
from ddp.extractors.mail_archive import MailArchiveExtractor


def test_pst_heuristic_extracts_identifiers(tmp_path: Path):
    path = tmp_path / "sample.pst"
    path.write_bytes(b"Subject KYC PAN ABCPD1234E Aadhaar 999999990019 end")
    result = MailArchiveExtractor().extract(path)
    assert result.status == "ok"
    hits = detect_sensitive_data(result.text)
    types = {h.detector_type for h in hits}
    assert "PAN" in types
    assert "AADHAAR" in types


def test_ost_heuristic_or_clear_status(tmp_path: Path):
    path = tmp_path / "empty.ost"
    path.write_bytes(b"\x00\x01\x02\x03")
    result = MailArchiveExtractor().extract(path)
    assert result.status in {"empty", "unsupported", "ok"}
