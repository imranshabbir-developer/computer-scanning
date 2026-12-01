from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ddp.connectors.registry import get_connector
from ddp.core.logging import get_logger
from ddp.detectors.engine import detect_sensitive_data
from ddp.extractors.registry import extract_text
from ddp.scanner.incremental import compute_content_hash, should_skip_unchanged
from ddp.storage.database import SessionLocal
from ddp.storage.models import DataSource, FileRecord, Finding, ScanJob

logger = get_logger(__name__)


def run_scan_job(scan_job_id: int) -> None:
    db = SessionLocal()
    try:
        job = db.get(ScanJob, scan_job_id)
        if not job:
            logger.error("scan job %s not found", scan_job_id)
            return
        source = db.get(DataSource, job.source_id)
        if not source:
            _fail(job, db, "source not found")
            return

        job.status = "running"
        job.started_at = datetime.now(timezone.utc)
        db.commit()

        connector = get_connector(source.source_type)
        try:
            discovered = connector.enumerate(source.connection_config or {})
        except Exception as exc:  # noqa: BLE001
            _fail(job, db, f"enumeration failed: {exc}")
            return

        job.files_discovered = len(discovered)
        db.commit()

        pan_total = 0
        aadhaar_total = 0
        files_with_findings = 0
        seen_paths: set[str] = set()

        for item in discovered:
            path_key = str(item.path)
            seen_paths.add(path_key)
            record = (
                db.query(FileRecord)
                .filter(FileRecord.source_id == source.id, FileRecord.file_path == path_key)
                .one_or_none()
            )
            if record is None:
                record = FileRecord(
                    source_id=source.id,
                    file_path=path_key,
                    file_name=item.path.name,
                    extension=item.path.suffix.lower().lstrip("."),
                )
                db.add(record)
                db.flush()

            record.size_bytes = item.size_bytes
            record.modified_at = item.modified_at
            record.file_name = item.path.name
            record.extension = item.path.suffix.lower().lstrip(".")

            if item.skip_reason:
                record.last_scan_status = item.skip_reason
                record.skip_reason = item.skip_reason
                record.last_scanned_at = datetime.now(timezone.utc)
                job.files_skipped += 1
                db.commit()
                continue

            local_path = None
            try:
                local_path = connector.open_local_path(source.connection_config or {}, item)
                content_hash = compute_content_hash(local_path)
                if should_skip_unchanged(record, item, content_hash, job.force_full):
                    record.last_scan_status = "skipped_unchanged"
                    record.skip_reason = "unchanged"
                    record.last_scanned_at = datetime.now(timezone.utc)
                    record.content_hash = content_hash
                    job.files_skipped += 1
                    db.commit()
                    continue

                extraction = extract_text(local_path)
                record.content_hash = content_hash
                record.last_scanned_at = datetime.now(timezone.utc)
                record.skip_reason = None

                if extraction.status != "ok":
                    record.last_scan_status = extraction.status
                    if extraction.status in {"unsupported", "empty", "ocr_required"}:
                        job.files_skipped += 1
                    else:
                        job.files_failed += 1
                    db.commit()
                    continue

                hits = detect_sensitive_data(extraction.text)
                # Drop extracted text immediately — do not retain document body.
                del extraction

                # Replace prior findings for this file on this job identity via new job rows only.
                file_had_finding = False
                for hit in hits:
                    db.add(
                        Finding(
                            scan_job_id=job.id,
                            file_record_id=record.id,
                            detector_type=hit.detector_type,
                            match_count=hit.match_count,
                            validation_status=hit.validation_status,
                            masked_evidence=hit.masked_evidence,
                        )
                    )
                    if hit.detector_type == "PAN":
                        pan_total += hit.match_count
                    elif hit.detector_type == "AADHAAR":
                        aadhaar_total += hit.match_count
                    file_had_finding = True

                if file_had_finding:
                    files_with_findings += 1
                    record.last_scan_status = "findings"
                else:
                    record.last_scan_status = "scanned"
                job.files_scanned += 1
                db.commit()
            except Exception as exc:  # noqa: BLE001
                logger.exception("file scan failed for job %s", scan_job_id)
                record.last_scan_status = "extraction_failed"
                record.skip_reason = "error"
                record.last_scanned_at = datetime.now(timezone.utc)
                job.files_failed += 1
                job.error_summary = (job.error_summary or "") + f"{item.path.name}: {exc}\n"
                db.commit()
            finally:
                if local_path is not None:
                    connector.cleanup(local_path)

        # Mark missing files from prior inventory.
        existing_rows = db.query(FileRecord).filter(FileRecord.source_id == source.id).all()
        for row in existing_rows:
            if row.file_path not in seen_paths:
                row.last_scan_status = "missing"
                row.last_scanned_at = datetime.now(timezone.utc)

        job.pan_detections = pan_total
        job.aadhaar_detections = aadhaar_total
        job.files_with_findings = files_with_findings
        job.status = "completed_with_errors" if job.files_failed else "completed"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
        logger.info(
            "scan job %s completed status=%s scanned=%s skipped=%s failed=%s",
            scan_job_id,
            job.status,
            job.files_scanned,
            job.files_skipped,
            job.files_failed,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("scan job %s crashed", scan_job_id)
        job = db.get(ScanJob, scan_job_id)
        if job:
            _fail(job, db, str(exc))
    finally:
        db.close()


def _fail(job: ScanJob, db: Session, message: str) -> None:
    job.status = "failed"
    job.error_summary = message
    job.completed_at = datetime.now(timezone.utc)
    db.commit()
