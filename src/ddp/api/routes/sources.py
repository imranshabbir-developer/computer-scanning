from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ddp.api.schemas import SourceCreate, SourceOut, ValidationOut
from ddp.connectors.registry import get_connector, supported_source_types
from ddp.core.paths import normalize_fs_path
from ddp.core.security import is_secret_field, seal_connection_secrets
from ddp.storage.database import get_db
from ddp.storage.models import DataSource, FileRecord, Finding, ScanJob

router = APIRouter(prefix="/sources", tags=["sources"])


def _sanitize_config(config: dict) -> dict:
    """Never echo secrets back to API clients."""
    cleaned = {}
    for key, value in (config or {}).items():
        if is_secret_field(key):
            cleaned[key] = "***"
        else:
            cleaned[key] = value
    return cleaned


def _to_out(source: DataSource) -> SourceOut:
    return SourceOut(
        id=source.id,
        name=source.name,
        source_type=source.source_type,
        connection_config=_sanitize_config(source.connection_config or {}),
        enabled=source.enabled,
        created_at=source.created_at,
        updated_at=source.updated_at,
    )


def _normalize_connection_config(source_type: str, config: dict) -> dict:
    normalized = dict(config or {})
    if source_type in {"local", "mounted_share", "nfs", "smb", "mfp_drop", "agent"}:
        raw = normalized.get("root_path")
        if isinstance(raw, str) and raw.strip():
            normalized["root_path"] = str(normalize_fs_path(raw))
    if source_type in {"sftp", "ftp"}:
        raw = normalized.get("remote_path")
        if isinstance(raw, str):
            normalized["remote_path"] = raw.strip()
        if "port" in normalized and normalized["port"] is not None:
            normalized["port"] = int(normalized["port"])
    return normalized


@router.get("/types")
def list_source_types() -> dict:
    return {"types": supported_source_types()}


@router.get("", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)) -> list[SourceOut]:
    rows = db.query(DataSource).order_by(DataSource.id.desc()).all()
    return [_to_out(row) for row in rows]


@router.post("", response_model=SourceOut, status_code=201)
def create_source(payload: SourceCreate, db: Session = Depends(get_db)) -> SourceOut:
    try:
        connector = get_connector(payload.source_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        config = _normalize_connection_config(payload.source_type, payload.connection_config)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    validation = connector.validate(config)
    if not validation.ok:
        raise HTTPException(status_code=400, detail=validation.message)
    if validation.resolved_root and payload.source_type not in {"sftp", "ftp"}:
        config["root_path"] = validation.resolved_root

    # Seal secrets only after successful validation; scan path logic unchanged.
    stored_config = seal_connection_secrets(config)

    source = DataSource(
        name=payload.name.strip(),
        source_type=payload.source_type,
        connection_config=stored_config,
        enabled=payload.enabled,
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return _to_out(source)


@router.get("/{source_id}", response_model=SourceOut)
def get_source(source_id: int, db: Session = Depends(get_db)) -> SourceOut:
    source = db.get(DataSource, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="source not found")
    return _to_out(source)


@router.delete("/{source_id}", status_code=204)
def delete_source(source_id: int, db: Session = Depends(get_db)) -> None:
    source = db.get(DataSource, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="source not found")

    job_ids = [jid for (jid,) in db.query(ScanJob.id).filter(ScanJob.source_id == source_id).all()]
    file_ids = [
        fid for (fid,) in db.query(FileRecord.id).filter(FileRecord.source_id == source_id).all()
    ]
    if job_ids:
        db.query(Finding).filter(Finding.scan_job_id.in_(job_ids)).delete(synchronize_session=False)
    if file_ids:
        db.query(Finding).filter(Finding.file_record_id.in_(file_ids)).delete(
            synchronize_session=False
        )
    db.query(ScanJob).filter(ScanJob.source_id == source_id).delete(synchronize_session=False)
    db.query(FileRecord).filter(FileRecord.source_id == source_id).delete(synchronize_session=False)
    db.delete(source)
    db.commit()


@router.post("/{source_id}/validate", response_model=ValidationOut)
def validate_source(source_id: int, db: Session = Depends(get_db)) -> ValidationOut:
    source = db.get(DataSource, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="source not found")
    connector = get_connector(source.source_type)
    result = connector.validate(source.connection_config or {})
    if result.ok and result.resolved_root and source.source_type not in {"sftp", "ftp"}:
        config = dict(source.connection_config or {})
        config["root_path"] = result.resolved_root
        source.connection_config = config
        db.commit()
    return ValidationOut(ok=result.ok, message=result.message, resolved_root=result.resolved_root)
