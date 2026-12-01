from __future__ import annotations

from ddp.connectors.base import BaseConnector
from ddp.connectors.ftp import FtpConnector
from ddp.connectors.local import (
    AgentEndpointConnector,
    LocalFolderConnector,
    MfpDropConnector,
    MountedShareConnector,
)
from ddp.connectors.sftp import SftpConnector

_CONNECTORS: dict[str, BaseConnector] = {
    "local": LocalFolderConnector(),
    "mounted_share": MountedShareConnector(),
    "nfs": MountedShareConnector(),
    "smb": MountedShareConnector(),
    "mfp_drop": MfpDropConnector(),
    "agent": AgentEndpointConnector(),
    "sftp": SftpConnector(),
    "ftp": FtpConnector(),
}


def get_connector(source_type: str) -> BaseConnector:
    key = source_type.lower().strip()
    if key not in _CONNECTORS:
        raise ValueError(f"unsupported source_type: {source_type}")
    return _CONNECTORS[key]


def supported_source_types() -> list[str]:
    return sorted(_CONNECTORS.keys())
