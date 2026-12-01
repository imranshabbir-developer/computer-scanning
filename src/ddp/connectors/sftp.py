from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from ddp.connectors.base import BaseConnector, ValidationResult
from ddp.core.config import settings
from ddp.core.exceptions import SourceValidationError
from ddp.core.logging import get_logger
from ddp.core.security import reveal_connection_secrets
from ddp.discovery.enumerator import DiscoveredFile
from ddp.extractors.registry import SUPPORTED_EXTENSIONS

logger = get_logger(__name__)


class SftpConnector(BaseConnector):
    """Agentless SFTP listing + download-to-temp for supported files."""

    source_type = "sftp"

    def _runtime_config(self, config: dict[str, Any] | None) -> dict[str, Any]:
        return reveal_connection_secrets(config or {})

    def validate(self, config: dict[str, Any]) -> ValidationResult:
        runtime = self._runtime_config(config)
        missing = [k for k in ("host", "username", "remote_path") if not runtime.get(k)]
        if missing:
            return ValidationResult(ok=False, message=f"missing fields: {', '.join(missing)}")
        if not runtime.get("password") and not runtime.get("private_key_path"):
            return ValidationResult(
                ok=False, message="provide password or private_key_path for SFTP auth"
            )
        try:
            client = self._connect(runtime)
            try:
                client.listdir(runtime["remote_path"])
            finally:
                client.close()
        except Exception as exc:  # noqa: BLE001
            return ValidationResult(ok=False, message="sftp validation failed")
        return ValidationResult(
            ok=True,
            message="sftp reachable",
            resolved_root=str(runtime["remote_path"]),
        )

    def enumerate(self, config: dict[str, Any]) -> list[DiscoveredFile]:
        runtime = self._runtime_config(config)
        result = self.validate(runtime)
        if not result.ok:
            raise SourceValidationError(result.message)

        client = self._connect(runtime)
        discovered: list[DiscoveredFile] = []
        try:
            self._walk(client, runtime["remote_path"], discovered)
        finally:
            client.close()
        return discovered

    def open_local_path(self, config: dict[str, Any], discovered: DiscoveredFile) -> Path:
        runtime = self._runtime_config(config)
        settings.temp_path.mkdir(parents=True, exist_ok=True)
        local = settings.temp_path / f"sftp_{os.getpid()}_{abs(hash(str(discovered.path)))}"
        local = local.with_suffix(discovered.path.suffix)
        client = self._connect(runtime)
        try:
            client.get(str(discovered.path).replace("\\", "/"), str(local))
        finally:
            client.close()
        return local

    def cleanup(self, path: Path) -> None:
        try:
            if path.exists() and settings.temp_path in path.resolve().parents:
                path.unlink(missing_ok=True)
        except OSError:
            logger.warning("failed to cleanup temp file")

    def _connect(self, config: dict[str, Any]):
        import paramiko

        host = config["host"]
        port = int(config.get("port", 22))
        username = config["username"]
        timeout = int(config.get("timeout_seconds", 15))

        client = paramiko.SSHClient()
        # Prefer known_hosts verification; AutoAdd only in development for demo hosts.
        client.load_system_host_keys()
        if settings.app_env == "development":
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        else:
            client.set_missing_host_key_policy(paramiko.RejectPolicy())

        connect_kwargs: dict[str, Any] = {
            "hostname": host,
            "port": port,
            "username": username,
            "timeout": timeout,
            "allow_agent": False,
            "look_for_keys": False,
        }
        if config.get("private_key_path"):
            key_path = Path(str(config["private_key_path"])).expanduser()
            if not key_path.is_file():
                raise ValueError("private_key_path is not a readable file")
            connect_kwargs["key_filename"] = str(key_path)
        if config.get("password"):
            connect_kwargs["password"] = config["password"]

        client.connect(**connect_kwargs)
        return client.open_sftp()

    def _walk(self, sftp, remote: str, out: list[DiscoveredFile]) -> None:
        from datetime import datetime, timezone

        remote = remote.rstrip("/") or "/"
        try:
            entries = sftp.listdir_attr(remote)
        except OSError:
            out.append(
                DiscoveredFile(
                    path=Path(remote), size_bytes=0, modified_at=None, skip_reason="access_denied"
                )
            )
            return

        for entry in entries:
            name = entry.filename
            if name in {".", ".."}:
                continue
            full = f"{remote}/{name}" if remote != "/" else f"/{name}"
            mode = entry.st_mode or 0
            import stat as stat_mod

            if stat_mod.S_ISDIR(mode):
                self._walk(sftp, full, out)
                continue

            path = Path(full)
            ext = path.suffix.lower().lstrip(".")
            size = int(entry.st_size or 0)
            modified = (
                datetime.fromtimestamp(entry.st_mtime, tz=timezone.utc)
                if entry.st_mtime
                else None
            )
            skip = None
            if ext not in SUPPORTED_EXTENSIONS:
                skip = "unsupported_extension"
            elif size > settings.max_file_size_bytes:
                skip = "max_file_size"
            out.append(
                DiscoveredFile(path=path, size_bytes=size, modified_at=modified, skip_reason=skip)
            )
