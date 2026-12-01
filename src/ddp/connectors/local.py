from __future__ import annotations

from pathlib import Path
from typing import Any

from ddp.connectors.base import BaseConnector, ValidationResult
from ddp.core.exceptions import SourceValidationError
from ddp.core.paths import normalize_fs_path
from ddp.discovery.enumerator import DiscoveredFile, enumerate_files


class LocalFolderConnector(BaseConnector):
    """Scans a local or OS-mounted folder (SMB/NFS mounts appear as local paths)."""

    source_type = "local"

    def validate(self, config: dict[str, Any]) -> ValidationResult:
        raw = (config or {}).get("root_path")
        if not raw or not isinstance(raw, str):
            return ValidationResult(ok=False, message="root_path is required")
        try:
            path = normalize_fs_path(raw)
            resolved = path.resolve(strict=False)
        except (OSError, ValueError) as exc:
            return ValidationResult(ok=False, message=f"cannot resolve path: {exc}")
        if not resolved.exists():
            return ValidationResult(ok=False, message=f"path does not exist: {resolved}")
        if not resolved.is_dir():
            return ValidationResult(ok=False, message=f"path is not a directory: {resolved}")
        try:
            next(resolved.iterdir(), None)
        except PermissionError:
            return ValidationResult(ok=False, message=f"permission denied: {resolved}")
        return ValidationResult(ok=True, message="path accessible", resolved_root=str(resolved))

    def enumerate(self, config: dict[str, Any]) -> list[DiscoveredFile]:
        result = self.validate(config)
        if not result.ok or not result.resolved_root:
            raise SourceValidationError(result.message)
        return enumerate_files(Path(result.resolved_root))

    def open_local_path(self, config: dict[str, Any], discovered: DiscoveredFile) -> Path:
        return discovered.path


class MountedShareConnector(LocalFolderConnector):
    """Same filesystem walk; labeled separately for access-method clarity."""

    source_type = "mounted_share"


class MfpDropConnector(LocalFolderConnector):
    """Scanner/MFP scan-to-folder drops — scan the deposit directory, not the device."""

    source_type = "mfp_drop"


class AgentEndpointConnector(LocalFolderConnector):
    """Endpoint agent scan of approved local folders on a laptop/desktop/server."""

    source_type = "agent"
