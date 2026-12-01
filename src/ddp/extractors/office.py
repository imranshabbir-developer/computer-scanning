from __future__ import annotations

from pathlib import Path

from ddp.extractors.base import BaseExtractor, ExtractionResult


class DocxExtractor(BaseExtractor):
    extensions = {"docx"}

    def extract(self, path: Path) -> ExtractionResult:
        try:
            from docx import Document

            document = Document(str(path))
            parts = [p.text for p in document.paragraphs if p.text]
            for table in document.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text:
                            parts.append(cell.text)
            text = "\n".join(parts).strip()
            if not text:
                return ExtractionResult(text="", status="empty")
            return ExtractionResult(text=text, status="ok")
        except Exception as exc:  # noqa: BLE001
            detail = str(exc).lower()
            if "password" in detail or "encrypted" in detail:
                return ExtractionResult(text="", status="encrypted", detail=str(exc))
            return ExtractionResult(text="", status="extraction_failed", detail=str(exc))


class XlsxExtractor(BaseExtractor):
    extensions = {"xlsx"}

    def extract(self, path: Path) -> ExtractionResult:
        try:
            from openpyxl import load_workbook

            workbook = load_workbook(str(path), read_only=True, data_only=True)
            parts: list[str] = []
            try:
                for sheet in workbook.worksheets:
                    for row in sheet.iter_rows(values_only=True):
                        for cell in row:
                            if cell is not None:
                                parts.append(str(cell))
            finally:
                workbook.close()
            text = "\n".join(parts).strip()
            if not text:
                return ExtractionResult(text="", status="empty")
            return ExtractionResult(text=text, status="ok")
        except Exception as exc:  # noqa: BLE001
            return ExtractionResult(text="", status="extraction_failed", detail=str(exc))
