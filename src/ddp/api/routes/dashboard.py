from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ddp.api.schemas import DashboardSummary
from ddp.storage.database import get_db
from ddp.storage.models import DataSource, FileRecord, Finding, ScanJob

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(db: Session = Depends(get_db)) -> DashboardSummary:
    total_sources = db.query(func.count(DataSource.id)).scalar() or 0
    total_files = db.query(func.count(FileRecord.id)).scalar() or 0
    scanned = (
        db.query(func.count(FileRecord.id))
        .filter(FileRecord.last_scan_status.in_(["scanned", "findings"]))
        .scalar()
        or 0
    )
    with_findings = (
        db.query(func.count(FileRecord.id))
        .filter(FileRecord.last_scan_status == "findings")
        .scalar()
        or 0
    )
    pan = (
        db.query(func.coalesce(func.sum(Finding.match_count), 0))
        .filter(Finding.detector_type == "PAN")
        .scalar()
        or 0
    )
    aadhaar = (
        db.query(func.coalesce(func.sum(Finding.match_count), 0))
        .filter(Finding.detector_type == "AADHAAR")
        .scalar()
        or 0
    )
    scan_errors = (
        db.query(func.count(ScanJob.id)).filter(ScanJob.status.in_(["failed", "completed_with_errors"])).scalar()
        or 0
    )
    latest = db.query(ScanJob).order_by(ScanJob.id.desc()).first()

    return DashboardSummary(
        total_sources=total_sources,
        total_files_discovered=total_files,
        total_files_scanned=scanned,
        files_with_sensitive_findings=with_findings,
        pan_candidates=int(pan),
        aadhaar_candidates=int(aadhaar),
        scan_errors=scan_errors,
        latest_scan_status=latest.status if latest else None,
    )
