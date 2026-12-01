from __future__ import annotations

import re
from pathlib import Path

from ddp.extractors.base import BaseExtractor, ExtractionResult

_PRINTABLE_RE = re.compile(rb"[\x09\x0a\x0d\x20-\x7e]{8,}")


class MailArchiveExtractor(BaseExtractor):
    """PST/OST discovery extractor.

    Tries structured parsers when installed. Otherwise performs bounded
    printable-string extraction so PAN/Aadhaar candidates in message bodies
    can still be discovered (common DLP approach for opaque mail stores).
    OST files are often inaccessible without Outlook profile context.
    """

    extensions = {"pst", "ost", "msg"}

    def extract(self, path: Path) -> ExtractionResult:
        suffix = path.suffix.lower().lstrip(".")
        if suffix == "msg":
            structured = self._extract_msg(path)
            if structured.status == "ok":
                return structured
        if suffix in {"pst", "ost"}:
            structured = self._extract_libpff(path)
            if structured.status == "ok":
                return structured

        heuristic = self._extract_printable_strings(path)
        if heuristic.status == "ok":
            detail = heuristic.detail
            if suffix == "ost":
                detail = (detail + "; ost_best_effort").strip("; ")
            return ExtractionResult(text=heuristic.text, status="ok", detail=detail)
        if suffix == "ost":
            return ExtractionResult(
                text="",
                status="unsupported",
                detail="ost parsing limited without Outlook profile; no extractable text found",
            )
        return heuristic

    def _extract_msg(self, path: Path) -> ExtractionResult:
        try:
            import extract_msg  # type: ignore
        except Exception:
            return ExtractionResult(text="", status="unsupported", detail="extract-msg not installed")
        try:
            message = extract_msg.Message(str(path))
            try:
                parts = [
                    message.subject or "",
                    message.body or "",
                    message.sender or "",
                ]
                text = "\n".join(p for p in parts if p).strip()
                if not text:
                    return ExtractionResult(text="", status="empty")
                return ExtractionResult(text=text, status="ok", detail="msg_structured")
            finally:
                message.close()
        except Exception as exc:  # noqa: BLE001
            return ExtractionResult(text="", status="extraction_failed", detail=str(exc))

    def _extract_libpff(self, path: Path) -> ExtractionResult:
        try:
            import pypff  # type: ignore
        except Exception:
            return ExtractionResult(text="", status="unsupported", detail="pypff not installed")
        try:
            store = pypff.file()
            store.open(str(path))
            try:
                root = store.get_root_folder()
                parts: list[str] = []
                self._walk_pypff_folder(root, parts, limit=5000)
                text = "\n".join(parts).strip()
                if not text:
                    return ExtractionResult(text="", status="empty", detail="pypff_empty")
                return ExtractionResult(text=text, status="ok", detail="pypff_structured")
            finally:
                store.close()
        except Exception as exc:  # noqa: BLE001
            return ExtractionResult(text="", status="extraction_failed", detail=str(exc))

    def _walk_pypff_folder(self, folder, parts: list[str], limit: int) -> None:
        if len(parts) >= limit:
            return
        for i in range(getattr(folder, "number_of_sub_messages", 0) or 0):
            if len(parts) >= limit:
                return
            try:
                message = folder.get_sub_message(i)
                for attr in ("subject", "plain_text_body", "html_body", "sender_name"):
                    value = getattr(message, attr, None)
                    if value:
                        if isinstance(value, bytes):
                            value = value.decode("utf-8", errors="replace")
                        parts.append(str(value))
            except Exception:  # noqa: BLE001
                continue
        for i in range(getattr(folder, "number_of_sub_folders", 0) or 0):
            if len(parts) >= limit:
                return
            try:
                self._walk_pypff_folder(folder.get_sub_folder(i), parts, limit)
            except Exception:  # noqa: BLE001
                continue

    def _extract_printable_strings(self, path: Path) -> ExtractionResult:
        chunks: list[str] = []
        total = 0
        max_chars = 1_500_000
        try:
            with path.open("rb") as handle:
                while total < max_chars:
                    block = handle.read(1024 * 1024)
                    if not block:
                        break
                    for match in _PRINTABLE_RE.findall(block):
                        text = match.decode("latin-1", errors="ignore")
                        chunks.append(text)
                        total += len(text)
                        if total >= max_chars:
                            break
        except OSError as exc:
            return ExtractionResult(text="", status="extraction_failed", detail=str(exc))
        text = "\n".join(chunks).strip()
        if not text:
            return ExtractionResult(text="", status="empty", detail="no_printable_strings")
        return ExtractionResult(text=text, status="ok", detail="archive_string_extraction")
