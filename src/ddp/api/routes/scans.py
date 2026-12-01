from __future__ import annotations

import threading

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ddp.api.schemas import ScanCreate, ScanOut
from ddp.scanner.orchestrator import run_scan_job
from ddp.storage.database import get_db
from ddp.storage.models import DataSource, ScanJob

router = APIRouter(tags=["scans"])


@router.post("/sources/{source_id}/scans", response_model=ScanOut, status_code=201)
def start_scan(
    source_id: int,
    payload: ScanCreate | None = None,
    db: Session = Depends(get_db),
) -> ScanOut:
    source = db.get(DataSource, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="source not found")
    if not source.enabled:
        raise HTTPException(status_code=400, detail="source is disabled")

    force_full = True if payload is None else bool(payload.force_full)
    job = ScanJob(source_id=source.id, status="queued", force_full=force_full)
    db.add(job)
    db.commit()
    db.refresh(job)

    thread = threading.Thread(target=run_scan_job, args=(job.id,), daemon=True)
    thread.start()
    return ScanOut.model_validate(job)


@router.get("/scans", response_model=list[ScanOut])
def list_scans(db: Session = Depends(get_db)) -> list[ScanOut]:
    rows = db.query(ScanJob).order_by(ScanJob.id.desc()).limit(100).all()
    return [ScanOut.model_validate(row) for row in rows]


@router.get("/scans/{scan_id}", response_model=ScanOut)
def get_scan(scan_id: int, db: Session = Depends(get_db)) -> ScanOut:
    job = db.get(ScanJob, scan_id)
    if not job:
        raise HTTPException(status_code=404, detail="scan not found")
    return ScanOut.model_validate(job)


@router.get("/scans/{scan_id}/progress", response_model=ScanOut)
def scan_progress(scan_id: int, db: Session = Depends(get_db)) -> ScanOut:
    return get_scan(scan_id, db)
