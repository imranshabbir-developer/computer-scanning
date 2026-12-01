from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    text: str
    status: str  # ok | unsupported | encrypted | extraction_failed | empty | ocr_required
    detail: str = ""


class BaseExtractor:
    extensions: set[str] = set()

    def supports(self, path: Path) -> bool:
        return path.suffix.lower().lstrip(".") in self.extensions

    def extract(self, path: Path) -> ExtractionResult:
        raise NotImplementedError
