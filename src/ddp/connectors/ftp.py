from __future__ import annotations

import os
from ftplib import FTP, error_perm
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


class FtpConnector(BaseConnector):
    """Agentless FTP connector. Transport is plaintext — label clearly in UI/docs."""

    source_type = "ftp"

    def _runtime_config(self, config: dict[str, Any] | None) -> dict[str, Any]:
        return reveal_connection_secrets(config or {})

    def validate(self, config: dict[str, Any]) -> ValidationResult:
        runtime = self._runtime_config(config)
        missing = [k for k in ("host", "username", "remote_path") if not runtime.get(k)]
        if missing:
            return ValidationResult(ok=False, message=f"missing fields: {', '.join(missing)}")
        if not runtime.get("password"):
            return ValidationResult(ok=False, message="password is required for FTP")
        try:
            client = self._connect(runtime)
            try:
                client.cwd(runtime["remote_path"])
            finally:
                self._close(client)
        except Exception:  # noqa: BLE001
            return ValidationResult(ok=False, message="ftp validation failed")
        return ValidationResult(
            ok=True,
            message="ftp reachable (insecure transport)",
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
            self._close(client)
        return discovered

    def open_local_path(self, config: dict[str, Any], discovered: DiscoveredFile) -> Path:
        runtime = self._runtime_config(config)
        settings.temp_path.mkdir(parents=True, exist_ok=True)
        local = settings.temp_path / f"ftp_{os.getpid()}_{abs(hash(str(discovered.path)))}"
        local = local.with_suffix(discovered.path.suffix)
        client = self._connect(runtime)
        try:
            remote = str(discovered.path).replace("\\", "/")
            with local.open("wb") as handle:
                client.retrbinary(f"RETR {remote}", handle.write)
        finally:
            self._close(client)
        return local

    def cleanup(self, path: Path) -> None:
        try:
            if path.exists() and settings.temp_path in path.resolve().parents:
                path.unlink(missing_ok=True)
        except OSError:
            logger.warning("failed to cleanup ftp temp file")

    def _connect(self, config: dict[str, Any]) -> FTP:
        host = config["host"]
        port = int(config.get("port", 21))
        timeout = int(config.get("timeout_seconds", 15))
        client = FTP()
        client.connect(host=host, port=port, timeout=timeout)
        client.login(user=config["username"], passwd=config.get("password") or "")
        client.set_pasv(True)
        return client

    def _close(self, client: FTP) -> None:
        try:
            client.quit()
        except Exception:  # noqa: BLE001
            try:
                client.close()
            except Exception:  # noqa: BLE001
                pass

    def _walk(self, client: FTP, remote: str, out: list[DiscoveredFile]) -> None:
        from datetime import datetime, timezone

        remote = remote.rstrip("/") or "/"
        try:
            entries = []
            client.dir(remote, entries.append)
        except error_perm:
            out.append(
                DiscoveredFile(
                    path=Path(remote), size_bytes=0, modified_at=None, skip_reason="access_denied"
                )
            )
            return

        # Prefer MLSD when available for reliable type/size.
        try:
            for name, facts in client.mlsd(remote):
                if name in {".", ".."}:
                    continue
                full = f"{remote}/{name}" if remote != "/" else f"/{name}"
                if facts.get("type") == "dir":
                    self._walk(client, full, out)
                    continue
                path = Path(full)
                ext = path.suffix.lower().lstrip(".")
                size = int(facts.get("size") or 0)
                modified = None
                modify = facts.get("modify")
                if modify and len(modify) >= 14:
                    try:
                        modified = datetime(
                            int(modify[0:4]),
                            int(modify[4:6]),
                            int(modify[6:8]),
                            int(modify[8:10]),
                            int(modify[10:12]),
                            int(modify[12:14]),
                            tzinfo=timezone.utc,
                        )
                    except ValueError:
                        modified = None
                skip = None
                if ext not in SUPPORTED_EXTENSIONS:
                    skip = "unsupported_extension"
                elif size > settings.max_file_size_bytes:
                    skip = "max_file_size"
                out.append(
                    DiscoveredFile(
                        path=path, size_bytes=size, modified_at=modified, skip_reason=skip
                    )
                )
            return
        except Exception:  # noqa: BLE001
            # Fall back to NLST names only.
            pass

        try:
            names = client.nlst(remote)
        except error_perm:
            return
        for full in names:
            name = full.rstrip("/").split("/")[-1]
            if name in {".", ".."}:
                continue
            path = Path(full if full.startswith("/") else f"{remote}/{name}")
            ext = path.suffix.lower().lstrip(".")
            skip = "unsupported_extension" if ext not in SUPPORTED_EXTENSIONS else None
            out.append(
                DiscoveredFile(path=path, size_bytes=0, modified_at=None, skip_reason=skip)
            )
