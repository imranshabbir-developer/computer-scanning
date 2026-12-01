from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ddp.core.config import settings
from ddp.core.logging import get_logger
from ddp.discovery.filters import DiscoveryFilters
from ddp.discovery.path_safety import is_under_root
from ddp.extractors.registry import SUPPORTED_EXTENSIONS

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class DiscoveredFile:
    path: Path
    size_bytes: int
    modified_at: datetime | None
    skip_reason: str | None = None


def enumerate_files(root: Path, filters: DiscoveryFilters | None = None) -> list[DiscoveredFile]:
    root = root.resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"root path not found or not a directory: {root}")

    filters = filters or DiscoveryFilters(
        max_file_size_bytes=settings.max_file_size_bytes,
        allowed_extensions=set(SUPPORTED_EXTENSIONS),
    )

    discovered: list[DiscoveredFile] = []
    follow = settings.follow_symlinks

    for current_root, dirnames, filenames in os.walk(root, followlinks=follow):
        # Prune excluded directories in-place.
        dirnames[:] = [d for d in dirnames if not filters.dir_excluded(d)]

        current_path = Path(current_root)
        if not follow and current_path.is_symlink():
            continue
        if not is_under_root(root, current_path):
            logger.warning("skipped escaped directory during walk")
            dirnames[:] = []
            continue

        for name in filenames:
            path = current_path / name
            try:
                if not follow and path.is_symlink():
                    discovered.append(
                        DiscoveredFile(
                            path=path, size_bytes=0, modified_at=None, skip_reason="symlink"
                        )
                    )
                    continue
                if not is_under_root(root, path):
                    discovered.append(
                        DiscoveredFile(
                            path=path, size_bytes=0, modified_at=None, skip_reason="path_escape"
                        )
                    )
                    continue
                stat = path.stat()
                modified = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                skip = filters.file_skip_reason(path, stat.st_size)
                discovered.append(
                    DiscoveredFile(
                        path=path,
                        size_bytes=stat.st_size,
                        modified_at=modified,
                        skip_reason=skip,
                    )
                )
            except OSError:
                discovered.append(
                    DiscoveredFile(
                        path=path, size_bytes=0, modified_at=None, skip_reason="access_denied"
                    )
                )

    return discovered
