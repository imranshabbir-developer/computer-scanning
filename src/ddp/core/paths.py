from __future__ import annotations

from pathlib import Path


def normalize_fs_path(raw: str) -> Path:
    """Normalize a user-supplied filesystem path (quotes, whitespace, ~)."""
    cleaned = (raw or "").strip().strip('"').strip("'")
    if not cleaned:
        raise ValueError("path is empty")
    return Path(cleaned).expanduser()
