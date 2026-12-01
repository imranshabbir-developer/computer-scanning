from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_EXCLUDED_DIRS = {
    ".git",
    ".svn",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "$RECYCLE.BIN",
    "System Volume Information",
}

DEFAULT_EXCLUDED_EXTENSIONS = {
    "exe",
    "dll",
    "bin",
    "iso",
    "img",
    "sys",
    "msi",
}


@dataclass(slots=True)
class DiscoveryFilters:
    max_file_size_bytes: int
    excluded_dirs: set[str] = field(default_factory=lambda: set(DEFAULT_EXCLUDED_DIRS))
    excluded_extensions: set[str] = field(default_factory=lambda: set(DEFAULT_EXCLUDED_EXTENSIONS))
    allowed_extensions: set[str] | None = None

    def dir_excluded(self, name: str) -> bool:
        return name in self.excluded_dirs or name.startswith(".")

    def file_skip_reason(self, path: Path, size_bytes: int) -> str | None:
        ext = path.suffix.lower().lstrip(".")
        if ext in self.excluded_extensions:
            return "excluded_extension"
        if self.allowed_extensions is not None and ext not in self.allowed_extensions:
            return "unsupported_extension"
        if size_bytes > self.max_file_size_bytes:
            return "max_file_size"
        return None
