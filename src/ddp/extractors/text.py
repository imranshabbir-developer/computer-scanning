from __future__ import annotations

from pathlib import Path

from ddp.extractors.base import BaseExtractor, ExtractionResult


class TextExtractor(BaseExtractor):
    # Common text-like office/export formats found on real endpoints and shares.
    extensions = {
        "txt",
        "csv",
        "tsv",
        "log",
        "md",
        "json",
        "xml",
        "html",
        "htm",
        "yaml",
        "yml",
        "ini",
        "cfg",
        "conf",
        "eml",
        "rtf",
        "sql",
        "properties",
    }

    def extract(self, path: Path) -> ExtractionResult:
        try:
            # Chunked read avoids loading huge files at once beyond a soft cap of chars.
            chunks: list[str] = []
            total = 0
            max_chars = 2_000_000
            with path.open("r", encoding="utf-8", errors="replace") as handle:
                while True:
                    block = handle.read(64 * 1024)
                    if not block:
                        break
                    chunks.append(block)
                    total += len(block)
                    if total >= max_chars:
                        break
            text = "".join(chunks)
            if not text.strip():
                return ExtractionResult(text="", status="empty")
            return ExtractionResult(text=text, status="ok")
        except OSError as exc:
            return ExtractionResult(text="", status="extraction_failed", detail=str(exc))
