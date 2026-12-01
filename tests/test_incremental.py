from datetime import datetime, timezone
from pathlib import Path

from ddp.discovery.enumerator import DiscoveredFile
from ddp.scanner.incremental import should_skip_unchanged
from ddp.storage.models import FileRecord


def test_skip_unchanged():
    modified = datetime(2024, 1, 1, tzinfo=timezone.utc)
    existing = FileRecord(
        source_id=1,
        file_path="a.txt",
        file_name="a.txt",
        size_bytes=10,
        modified_at=modified,
        content_hash="abc",
        last_scan_status="scanned",
    )
    discovered = DiscoveredFile(path=Path("a.txt"), size_bytes=10, modified_at=modified)
    assert should_skip_unchanged(existing, discovered, "abc", force_full=False) is True
    assert should_skip_unchanged(existing, discovered, "abc", force_full=True) is False
    assert should_skip_unchanged(existing, discovered, "zzz", force_full=False) is False
    existing.last_scan_status = "findings"
    assert should_skip_unchanged(existing, discovered, "abc", force_full=False) is True
