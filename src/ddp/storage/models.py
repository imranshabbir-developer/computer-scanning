from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ddp.storage.database import Base


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    # Non-secret connection details only. Secrets referenced by env key names if needed.
    connection_config: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    scan_jobs: Mapped[list[ScanJob]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    file_records: Mapped[list[FileRecord]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class ScanJob(Base):
    __tablename__ = "scan_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="queued")
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    files_discovered: Mapped[int] = mapped_column(Integer, default=0)
    files_scanned: Mapped[int] = mapped_column(Integer, default=0)
    files_skipped: Mapped[int] = mapped_column(Integer, default=0)
    files_failed: Mapped[int] = mapped_column(Integer, default=0)
    pan_detections: Mapped[int] = mapped_column(Integer, default=0)
    aadhaar_detections: Mapped[int] = mapped_column(Integer, default=0)
    files_with_findings: Mapped[int] = mapped_column(Integer, default=0)
    force_full: Mapped[bool] = mapped_column(Boolean, default=False)
    error_summary: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    source: Mapped[DataSource] = relationship(back_populates="scan_jobs")
    findings: Mapped[list[Finding]] = relationship(back_populates="scan_job")


class FileRecord(Base):
    __tablename__ = "file_records"
    __table_args__ = (
        UniqueConstraint("source_id", "file_path", name="uq_file_source_path"),
        Index("ix_file_records_source_hash", "source_id", "content_hash"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False, index=True)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    extension: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    modified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    content_hash: Mapped[Optional[str]] = mapped_column(String(128))
    last_scan_status: Mapped[Optional[str]] = mapped_column(String(64))
    last_scanned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    skip_reason: Mapped[Optional[str]] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    source: Mapped[DataSource] = relationship(back_populates="file_records")
    findings: Mapped[list[Finding]] = relationship(back_populates="file_record")


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (
        Index("ix_findings_detector", "detector_type"),
        Index("ix_findings_scan", "scan_job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scan_job_id: Mapped[int] = mapped_column(ForeignKey("scan_jobs.id"), nullable=False)
    file_record_id: Mapped[int] = mapped_column(ForeignKey("file_records.id"), nullable=False)
    detector_type: Mapped[str] = mapped_column(String(32), nullable=False)
    match_count: Mapped[int] = mapped_column(Integer, default=0)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="candidate")
    masked_evidence: Mapped[Optional[str]] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    scan_job: Mapped[ScanJob] = relationship(back_populates="findings")
    file_record: Mapped[FileRecord] = relationship(back_populates="findings")
