from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from ddp.api.schemas import FindingOut
from ddp.storage.database import get_db
from ddp.storage.models import DataSource, FileRecord, Finding

router = APIRouter(prefix="/findings", tags=["findings"])


@router.get("", response_model=list[FindingOut])
def list_findings(
    scan_id: int | None = None,
    detector_type: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[FindingOut]:
    query = (
        db.query(Finding)
        .options(joinedload(Finding.file_record).joinedload(FileRecord.source))
        .order_by(Finding.id.desc())
    )
    if scan_id is not None:
        query = query.filter(Finding.scan_job_id == scan_id)
    if detector_type:
        query = query.filter(Finding.detector_type == detector_type.upper())

    rows = query.offset(offset).limit(limit).all()
    results: list[FindingOut] = []
    for row in rows:
        file_rec = row.file_record
        source: DataSource | None = file_rec.source if file_rec else None
        results.append(
            FindingOut(
                id=row.id,
                scan_job_id=row.scan_job_id,
                file_record_id=row.file_record_id,
                detector_type=row.detector_type,
                match_count=row.match_count,
                validation_status=row.validation_status,
                masked_evidence=row.masked_evidence,
                created_at=row.created_at,
                file_path=file_rec.file_path if file_rec else None,
                file_name=file_rec.file_name if file_rec else None,
                source_name=source.name if source else None,
            )
        )
    return results
