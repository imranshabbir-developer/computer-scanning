"""Generate synthetic DOCX/XLSX fixtures for the demo."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo_data"


def main() -> None:
    _docx()
    _xlsx()
    print("Generated office fixtures under demo_data/")


def _docx() -> None:
    from docx import Document

    path = DEMO / "hr" / "employee_details.docx"
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    doc.add_heading("Synthetic HR packet", level=1)
    doc.add_paragraph("TEST DATA ONLY — not real identities.")
    doc.add_paragraph("Candidate PAN: ABCPD1234E")
    doc.add_paragraph("UIDAI test Aadhaar: 9999-9999-0019")
    doc.save(path)


def _xlsx() -> None:
    from openpyxl import Workbook

    path = DEMO / "finance" / "tax_records.xlsx"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "synthetic"
    ws.append(["record_id", "pan", "aadhaar", "note"])
    ws.append(["T-1", "AABPL5678C", "999999990019", "test"])
    ws.append(["T-2", "NONE", "234567890128", "bad checksum"])
    wb.save(path)


if __name__ == "__main__":
    main()
