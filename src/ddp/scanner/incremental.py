from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path

from ddp.discovery.enumerator import DiscoveredFile
from ddp.storage.models import FileRecord


def compute_content_hash(path: Path, max_bytes: int = 8 * 1024 * 1024) -> str:
    """SHA-256 of file content up to max_bytes (bounded for large files)."""
    digest = hashlib.sha256()
    remaining = max_bytes
    with path.open("rb") as handle:
        while remaining > 0:
            chunk = handle.read(min(64 * 1024, remaining))
            if not chunk:
                break
            digest.update(chunk)
            remaining -= len(chunk)
    return digest.hexdigest()


def _same_mtime(left: datetime | None, right: datetime | None) -> bool:
    if left is None or right is None:
        return left is right
    # Compare at second precision to avoid DB/OS microsecond drift.
    return int(left.timestamp()) == int(right.timestamp())


def should_skip_unchanged(
    existing: FileRecord | None,
    discovered: DiscoveredFile,
    content_hash: str | None,
    force_full: bool,
) -> bool:
    if force_full or existing is None:
        return False
    if existing.size_bytes != discovered.size_bytes:
        return False
    if not _same_mtime(existing.modified_at, discovered.modified_at):
        return False
    if content_hash and existing.content_hash and existing.content_hash != content_hash:
        return False
    if existing.last_scan_status in {"scanned", "findings", "skipped_unchanged"}:
        return True
    return False
