from pathlib import Path

from ddp.extractors.registry import extract_text


def test_text_extractor(tmp_path: Path):
    path = tmp_path / "sample.txt"
    path.write_text("hello ABCPD1234E", encoding="utf-8")
    result = extract_text(path)
    assert result.status == "ok"
    assert "ABCPD1234E" in result.text


def test_unsupported_extension(tmp_path: Path):
    path = tmp_path / "blob.bin"
    path.write_bytes(b"\x00\x01")
    result = extract_text(path)
    assert result.status == "unsupported"


def test_empty_file(tmp_path: Path):
    path = tmp_path / "empty.txt"
    path.write_text("   ", encoding="utf-8")
    result = extract_text(path)
    assert result.status == "empty"
