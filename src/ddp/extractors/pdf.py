from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from ddp.extractors.base import BaseExtractor, ExtractionResult


class PdfExtractor(BaseExtractor):
    extensions = {"pdf"}

    def extract(self, path: Path) -> ExtractionResult:
        try:
            reader = PdfReader(str(path))
            if reader.is_encrypted:
                return ExtractionResult(text="", status="encrypted", detail="password-protected pdf")

            parts: list[str] = []
            for page in reader.pages:
                try:
                    parts.append(page.extract_text() or "")
                except Exception:
                    continue
            text = "\n".join(parts).strip()
            if not text:
                return ExtractionResult(
                    text="",
                    status="ocr_required",
                    detail="no extractable text; likely image-only PDF",
                )
            return ExtractionResult(text=text, status="ok")
        except Exception as exc:  # noqa: BLE001 - convert to status
            return ExtractionResult(text="", status="extraction_failed", detail=str(exc))
