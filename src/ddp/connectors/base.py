from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ddp.discovery.enumerator import DiscoveredFile


@dataclass(frozen=True, slots=True)
class ValidationResult:
    ok: bool
    message: str
    resolved_root: str | None = None


class BaseConnector(ABC):
    source_type: str

    @abstractmethod
    def validate(self, config: dict[str, Any]) -> ValidationResult:
        raise NotImplementedError

    @abstractmethod
    def enumerate(self, config: dict[str, Any]) -> list[DiscoveredFile]:
        raise NotImplementedError

    @abstractmethod
    def open_local_path(self, config: dict[str, Any], discovered: DiscoveredFile) -> Path:
        """Return a local filesystem path for extraction (may be a temp copy for remote)."""
        raise NotImplementedError

    def cleanup(self, path: Path) -> None:
        """Optional cleanup for temp downloads."""
        return None
