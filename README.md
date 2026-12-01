# DDP — Sensitive Data Discovery (Phase 1 MVP)

Discovers **PAN** and **Aadhaar** candidates across Phase 1 file sources, with masked findings, incremental scanning, and a dashboard.

## Client Phase 1 coverage

| Client requirement | Implementation |
|---|---|
| Local Windows/Linux folders (via agent) | `local` + `agent` source types; endpoint runner `python -m ddp.agent` |
| SMB/CIFS, NAS, NFS | `smb` / `nfs` / `mounted_share` (OS-mounted paths) |
| FTP agentless | `ftp` connector (plaintext transport, labeled insecure) |
| SFTP agentless | `sftp` connector (Paramiko; host-key policy hardened outside development) |
| Scanner/MFP drop folders | `mfp_drop` (scan deposit folder) |
| Employee laptops/desktops via agent | `ddp-agent` / `python -m ddp.agent --path <approved>` |
| PST/OST archives | `.pst` / `.ost` / `.msg` extractor (structured parser when available + bounded string extraction fallback) |
| PAN / Aadhaar detection | Deterministic detectors + masking + Verhoeff for Aadhaar |
| Incremental scanning | Size/mtime/hash skip |
| Dashboard | Sources, scans, masked findings, search/filters/pagination |

## Quick start (Windows)

```powershell
cd C:\Users\imran.shabbir\Desktop\DDP
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts\init_db.py
uvicorn ddp.api.app:app --host 127.0.0.1 --port 8000 --reload
```

Open http://127.0.0.1:8000

### Endpoint agent example

```powershell
python -m ddp.agent --api http://127.0.0.1:8000 --name "Laptop-Demo" --path "C:\path\approved" --force-full
```

### End-to-end check

```powershell
python scripts\e2e_phase1_check.py
pytest -q
```

## Security

See `docs/SECURITY.md`. Raw PAN/Aadhaar are not stored or shown. FTP is insecure by design and labeled as such. Set `DDP_SECRET_KEY` for shared environments.

## Notes for client demo

- Mounted SMB/NFS means the OS mounts the share, then DDP scans the path.
- Live FTP/SFTP demos need a reachable test server with read-only credentials.
- OST files may be limited without Outlook profile context; fixture + fallback extraction still demonstrate discovery intent.
