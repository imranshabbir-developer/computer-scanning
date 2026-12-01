from __future__ import annotations

from pathlib import Path

from ddp.extractors.base import ExtractionResult
from ddp.extractors.mail_archive import MailArchiveExtractor
from ddp.extractors.office import DocxExtractor, XlsxExtractor
from ddp.extractors.pdf import PdfExtractor
from ddp.extractors.text import TextExtractor

_EXTRACTORS = [
    TextExtractor(),
    PdfExtractor(),
    DocxExtractor(),
    XlsxExtractor(),
    MailArchiveExtractor(),
]

SUPPORTED_EXTENSIONS = sorted({ext for extractor in _EXTRACTORS for ext in extractor.extensions})


def extract_text(path: Path) -> ExtractionResult:
    suffix = path.suffix.lower().lstrip(".")
    for extractor in _EXTRACTORS:
        if extractor.supports(path):
            return extractor.extract(path)
    return ExtractionResult(
        text="",
        status="unsupported",
        detail=f"no extractor for .{suffix}" if suffix else "no file extension",
    )
