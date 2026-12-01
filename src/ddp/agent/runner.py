"""Endpoint agent: scan only approved local folders and report via central API.

Usage:
  python -m ddp.agent --api http://127.0.0.1:8000 --name "Laptop-Imran" --path "D:\\approved\\hr"
"""

from __future__ import annotations

import argparse
import socket
import sys
from pathlib import Path

import httpx

from ddp.core.logging import get_logger, setup_logging
from ddp.core.paths import normalize_fs_path

logger = get_logger(__name__)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DDP endpoint agent (approved-path scanner)")
    parser.add_argument("--api", default="http://127.0.0.1:8000", help="Central API base URL")
    parser.add_argument("--name", default=f"agent-{socket.gethostname()}", help="Source display name")
    parser.add_argument(
        "--path",
        action="append",
        dest="paths",
        required=True,
        help="Approved folder to scan (repeatable)",
    )
    parser.add_argument("--force-full", action="store_true", help="Force full rescan")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args(argv)
    setup_logging(args.log_level)

    api = args.api.rstrip("/")
    try:
        with httpx.Client(base_url=api, timeout=60.0) as client:
            health = client.get("/health")
            health.raise_for_status()
            for raw_path in args.paths:
                path = normalize_fs_path(raw_path)
                if not path.exists() or not path.is_dir():
                    logger.error("approved path not available: %s", path)
                    return 2
                payload = {
                    "name": f"{args.name}:{path.name}",
                    "source_type": "agent",
                    "connection_config": {
                        "root_path": str(path.resolve()),
                        "hostname": socket.gethostname(),
                        "agent": True,
                    },
                    "enabled": True,
                }
                created = client.post("/sources", json=payload)
                if created.status_code >= 400:
                    logger.error("source create failed: %s", created.text)
                    return 3
                source = created.json()
                source_id = source["id"]
                logger.info("registered agent source id=%s path=%s", source_id, path)
                scan = client.post(
                    f"/sources/{source_id}/scans",
                    json={"force_full": bool(args.force_full)},
                )
                scan.raise_for_status()
                job = scan.json()
                logger.info("queued scan job id=%s for source %s", job.get("id"), source_id)
                _wait_for_scan(client, job["id"])
        return 0
    except Exception as exc:  # noqa: BLE001
        logger.error("agent run failed: %s", exc)
        return 1


def _wait_for_scan(client: httpx.Client, scan_id: int, attempts: int = 120) -> None:
    import time

    for _ in range(attempts):
        row = client.get(f"/scans/{scan_id}").json()
        status = row.get("status")
        if status in {"completed", "completed_with_errors", "failed"}:
            logger.info(
                "scan %s finished status=%s scanned=%s findings_files=%s pan=%s aadhaar=%s",
                scan_id,
                status,
                row.get("files_scanned"),
                row.get("files_with_findings"),
                row.get("pan_detections"),
                row.get("aadhaar_detections"),
            )
            return
        time.sleep(1)
    logger.warning("scan %s still running after wait window", scan_id)


if __name__ == "__main__":
    sys.exit(main())
