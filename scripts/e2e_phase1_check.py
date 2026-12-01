"""End-to-end Phase 1 capability check against a running API."""

from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path

import httpx

from ddp.connectors.registry import supported_source_types
from ddp.extractors.registry import SUPPORTED_EXTENSIONS, extract_text


API = "http://127.0.0.1:8000"


def wait_scan(client: httpx.Client, scan_id: int) -> dict:
    for _ in range(90):
        row = client.get(f"/scans/{scan_id}").json()
        if row["status"] in {"completed", "completed_with_errors", "failed"}:
            return row
        time.sleep(0.5)
    raise TimeoutError(f"scan {scan_id} did not finish")


def main() -> int:
    failures: list[str] = []
    required_types = {
        "local",
        "agent",
        "mfp_drop",
        "mounted_share",
        "smb",
        "nfs",
        "sftp",
        "ftp",
    }
    have = set(supported_source_types())
    missing = required_types - have
    if missing:
        failures.append(f"missing source types: {sorted(missing)}")

    for ext in ("pst", "ost", "msg", "txt", "pdf", "docx", "xlsx"):
        if ext not in SUPPORTED_EXTENSIONS:
            failures.append(f"missing extractor extension: {ext}")

    with tempfile.TemporaryDirectory(prefix="ddp_e2e_") as tmp:
        root = Path(tmp)
        sample = root / "kyc.txt"
        sample.write_text("PAN ABCPD1234E Aadhaar 9999 9999 0019", encoding="utf-8")
        archive = root / "mail.pst"
        archive.write_bytes(b"mail body PAN AABPL5678C Aadhaar 999999990019")

        extracted = extract_text(archive)
        if extracted.status != "ok":
            failures.append(f"pst extraction failed: {extracted.status} {extracted.detail}")

        try:
            with httpx.Client(base_url=API, timeout=60.0) as client:
                client.get("/health").raise_for_status()
                for source_type in ("local", "mfp_drop", "agent", "mounted_share", "smb", "nfs"):
                    created = client.post(
                        "/sources",
                        json={
                            "name": f"e2e-{source_type}",
                            "source_type": source_type,
                            "connection_config": {"root_path": str(root)},
                        },
                    )
                    if created.status_code >= 400:
                        failures.append(f"{source_type} create failed: {created.text}")
                        continue
                    source_id = created.json()["id"]
                    scan = client.post(
                        f"/sources/{source_id}/scans", json={"force_full": True}
                    )
                    scan.raise_for_status()
                    result = wait_scan(client, scan.json()["id"])
                    if result["status"] not in {"completed", "completed_with_errors"}:
                        failures.append(f"{source_type} scan status={result['status']}")
                    if result.get("pan_detections", 0) < 1 or result.get("aadhaar_detections", 0) < 1:
                        failures.append(
                            f"{source_type} expected detections, got pan={result.get('pan_detections')} aadhaar={result.get('aadhaar_detections')}"
                        )

                # Incremental skip check on local source just created
                sources = client.get("/sources").json()
                local = next(s for s in sources if s["name"] == "e2e-local")
                scan2 = client.post(
                    f"/sources/{local['id']}/scans", json={"force_full": False}
                ).json()
                result2 = wait_scan(client, scan2["id"])
                if result2.get("files_scanned", 1) != 0 and result2.get("files_skipped", 0) == 0:
                    failures.append("incremental scan did not skip unchanged files")

                # Negative checks for remote connectors without servers
                bad_ftp = client.post(
                    "/sources",
                    json={
                        "name": "e2e-ftp-bad",
                        "source_type": "ftp",
                        "connection_config": {
                            "host": "127.0.0.1",
                            "port": 1,
                            "username": "x",
                            "password": "y",
                            "remote_path": "/",
                        },
                    },
                )
                if bad_ftp.status_code < 400:
                    failures.append("ftp should fail validation against closed port")
                bad_sftp = client.post(
                    "/sources",
                    json={
                        "name": "e2e-sftp-bad",
                        "source_type": "sftp",
                        "connection_config": {
                            "host": "127.0.0.1",
                            "port": 1,
                            "username": "x",
                            "password": "y",
                            "remote_path": "/",
                        },
                    },
                )
                if bad_sftp.status_code < 400:
                    failures.append("sftp should fail validation against closed port")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"api e2e error: {exc}")

    if failures:
        print("E2E FAILURES:")
        for item in failures:
            print(f" - {item}")
        return 1
    print("E2E PASS: Phase 1 source types, detectors, mail archive, incremental, remote validation")
    return 0


if __name__ == "__main__":
    sys.exit(main())
