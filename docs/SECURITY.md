# Security notes (Phase 1)

## Data handling
- Raw PAN / Aadhaar values are not persisted. Only masked evidence, counts, and validation status are stored.
- Extracted document text is discarded after detection.
- Logs redact identifier-like patterns and credential literals.

## Secrets
- Never commit `.env`.
- Set `DDP_SECRET_KEY` in shared/demo/production environments.
- SFTP passwords are sealed at rest (`enc:…`) before database persistence and never returned by the API.

## Path safety
- Local scans are limited to the configured root.
- Symlinks are skipped by default (`FOLLOW_SYMLINKS=false`).
- Source creation validates that the root exists and is readable.

## HTTP hardening
- Security headers: CSP, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, COOP/CORP.
- OpenAPI `/docs` is enabled only when `APP_ENV=development`.
- Unhandled exceptions return a generic 500 body (no stack traces to clients).
- Dashboard output HTML-escapes API fields to prevent stored XSS via file paths/names.

## Operational guidance
- Bind to localhost unless an authenticated reverse proxy is in place.
- Prefer SFTP over FTP; verify host keys outside development.
- FTP is plaintext and must be demonstrated only as a legacy/agentless option with that risk stated.
- Endpoint agent (`python -m ddp.agent`) may scan only explicitly approved folders passed on the command line.
- Use synthetic identifiers for demos and fixtures only.
