from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class SourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    source_type: str = Field(min_length=1, max_length=64)
    connection_config: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True

    @field_validator("source_type")
    @classmethod
    def normalize_type(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("connection_config")
    @classmethod
    def limit_connection_config(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(value) > 32:
            raise ValueError("connection_config has too many keys")
        for key, item in value.items():
            if not isinstance(key, str) or len(key) > 64:
                raise ValueError("invalid connection_config key")
            if isinstance(item, str) and len(item) > 4096:
                raise ValueError("connection_config value too large")
        return value


class SourceOut(BaseModel):
    id: int
    name: str
    source_type: str
    connection_config: dict[str, Any]
    enabled: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ValidationOut(BaseModel):
    ok: bool
    message: str
    resolved_root: Optional[str] = None


class ScanCreate(BaseModel):
    # Default full scan so a newly chosen path is always re-checked.
    force_full: bool = True


class ScanOut(BaseModel):
    id: int
    source_id: int
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    files_discovered: int
    files_scanned: int
    files_skipped: int
    files_failed: int
    pan_detections: int
    aadhaar_detections: int
    files_with_findings: int
    force_full: bool
    error_summary: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class FindingOut(BaseModel):
    id: int
    scan_job_id: int
    file_record_id: int
    detector_type: str
    match_count: int
    validation_status: str
    masked_evidence: Optional[str] = None
    created_at: datetime
    file_path: Optional[str] = None
    file_name: Optional[str] = None
    source_name: Optional[str] = None

    model_config = {"from_attributes": True}


class DashboardSummary(BaseModel):
    total_sources: int
    total_files_discovered: int
    total_files_scanned: int
    files_with_sensitive_findings: int
    pan_candidates: int
    aadhaar_candidates: int
    scan_errors: int
    latest_scan_status: Optional[str] = None
