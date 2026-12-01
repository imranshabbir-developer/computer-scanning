# Phase 1 MVP --- Sensitive Data Discovery Platform

## Cursor Implementation Brief

**Project:** Client Data Discovery Platform (Phase 1)\
**Primary owner:** Imran\
**Supporting owner:** Rameez\
**Internal MVP readiness:** 1 December 2026\
**Client demonstration:** 2 December 2026\
**Primary sensitive data types:** Indian PAN and Aadhaar numbers

------------------------------------------------------------------------

## 1. Purpose

Build a working MVP that discovers sensitive personal information in
files across an organization's file-based data estate.

The platform must scan authorized file locations, extract readable text,
detect PAN and Aadhaar patterns, record findings securely, and present
scan results in a simple dashboard.

The MVP should demonstrate a complete end-to-end flow:

1.  Configure a data source.
2.  Connect to the source.
3.  Discover files.
4.  Extract text from supported file formats.
5.  Detect PAN and Aadhaar candidates.
6.  Store scan metadata and findings securely.
7.  Display results and scan history.
8.  Perform incremental scans so unchanged files are not needlessly
    reprocessed.

**This is a data discovery and classification product, not a chatbot.**
Do not introduce an LLM unless the existing project already depends on
one and there is a clear, justified use case. Deterministic parsing,
regular expressions, and validation rules are the default for Phase 1.

## 2. Critical instructions for Cursor

Before changing code:

1.  Inspect the entire existing repository: directory structure, README,
    dependencies, configuration, database models, APIs, UI, tests, and
    current POC functionality.
2.  Identify what already works. The existing POC reportedly includes
    local/agent scanning, mounted shares, FTP, PST support, PAN/Aadhaar
    detection, and incremental scanning. Verify each capability in code;
    do not assume it is complete.
3.  Do not rewrite or replace working components just to use a different
    architecture or library.
4.  Preserve existing interfaces and working behavior unless a change is
    necessary. Avoid broad refactors.
5.  Prepare a short implementation plan listing:
    -   Existing functionality found
    -   Missing or incomplete functionality
    -   Files that need modification
    -   Risks and dependencies
6.  Then implement the smallest safe set of changes needed to reach the
    MVP.
7.  Add or update tests for every meaningful change.
8.  Do not claim a connector or feature works unless it has been tested
    successfully.
9.  If a credential, server, sample archive, or operating-system
    capability is unavailable, implement a clear configuration path and
    report the limitation. Never fabricate a successful scan.
10. Keep secrets out of source code, logs, screenshots, and Git. Use
    environment variables or a secrets mechanism.

**Work in small, reviewable steps. Do not destroy, rename, or replace
the existing project structure without explaining why.**

## 3. Phase 1 scope

### 3.1 In-scope data sources

  -----------------------------------------------------------------------
  Source                  Expected access method  MVP behavior
  ----------------------- ----------------------- -----------------------
  Local Windows folders   Local scanner/agent     Scan configured,
                                                  authorized folders

  Local Linux folders     Local scanner/agent     Scan configured,
                                                  authorized folders

  Mounted SMB/CIFS shares OS mount or supported   Scan files accessible
                          SMB connector           to the service account

  NAS shares              Mounted SMB/NFS or      Scan accessible shared
                          supported connector     directories

  NFS shares              OS mount                Scan configured mounted
                                                  paths

  FTP servers             Agentless connector     List and retrieve
                                                  supported files using
                                                  configured credentials

  SFTP servers            Agentless connector     List and retrieve
                                                  supported files using
                                                  configured credentials

  Scanner/MFP drop        Local or mounted folder Scan files deposited in
  folders                                         configured
                                                  scan-to-folder
                                                  locations

  Employee                Installed agent         Scan only approved
  desktops/laptops                                folders and file types

  PST/OST archives        Archive parser          Extract accessible
                                                  message content and
                                                  supported attachments
                                                  where feasible
  -----------------------------------------------------------------------

**Important distinctions:** - Agent-based: a scanner process runs on a
managed Windows/Linux endpoint and scans approved paths. - Agentless:
the central service connects to a remote FTP/SFTP server using
credentials; no scanner agent is installed on that remote server. -
SMB/NAS/NFS may be scanned through an operating-system mount for the
MVP. Do not claim a native protocol connector if the implementation only
scans mounted paths. - Scanner/MFP devices are not themselves the main
scanning target in this phase. The MVP scans the folder where scanned
documents are deposited. - PST/OST support must be verified against
actual library and format compatibility. OST parsing may have
limitations; document them clearly.

### 3.2 In-scope detection

-   Indian PAN candidate detection.
-   Aadhaar candidate detection.
-   Validation and false-positive reduction where practical.
-   Detection counts and file-level results.
-   Incremental scanning of new and modified files.
-   Scan status, errors, and scan history.

### 3.3 Explicitly out of scope for Phase 1

Do not build these unless they already exist and are stable:

-   Database discovery (SQL/NoSQL)
-   Cloud object storage discovery (S3, Azure Blob, Google Cloud
    Storage)
-   SaaS application discovery
-   Full OCR pipeline for image-only documents
-   Enterprise compliance policy engine
-   Automated remediation, deletion, masking, or quarantine
-   Endpoint management/deployment at enterprise scale
-   Complex RBAC/SSO integrations
-   Production-grade distributed orchestration across thousands of
    endpoints

Design clean extension points where practical, but prioritize a reliable
file-scanning demonstration.

## 4. Main user journey

A demo user should be able to:

1.  Open the application.
2.  Add a data source by selecting a source type and entering a path or
    connection details.
3.  Validate the connection or path.
4.  Start a scan.
5.  See scan progress and status.
6.  View summary metrics:
    -   Sources configured
    -   Files discovered
    -   Files scanned
    -   Files skipped
    -   Files failed
    -   Files containing sensitive data
    -   PAN detections
    -   Aadhaar detections
7.  Open a finding and see:
    -   Source name
    -   File path (with sensitive path access controlled where
        practical)
    -   File type
    -   Detection type
    -   Count of matches
    -   Scan timestamp
    -   Validation status/confidence category, if implemented
8.  Review previous scans and compare incremental scan results.

Never show full PAN or Aadhaar values in the dashboard. Mask values, for
example `ABCDE****F` and `**** **** 1234`, and avoid storing raw values
unless there is a documented, approved need. Prefer storing masked
evidence, counts, and minimal context.

## 5. Suggested architecture

Adapt this to the existing repository rather than imposing it blindly.

``` text
                  Web Dashboard
                       |
                    Backend API
                       |
             Scan Orchestrator / Queue
                       |
       +---------------+----------------+
       |               |                |
   Local Agent     File Connectors   Archive Reader
       |               |                |
       +---------------+----------------+
                       |
                 File Enumeration
                       |
                 Text Extraction
                       |
             Sensitive Data Detection
                  /            \
               PAN            Aadhaar
                  \            /
                  Findings + Scan Metadata
                       |
                    Database
```

Recommended logical modules:

-   `sources`: source configuration and connection validation
-   `connectors`: local, mounted share, FTP, SFTP
-   `agent`: endpoint-side scanning, if already part of the POC
-   `discovery`: file enumeration and filtering
-   `extractors`: text extraction per file type
-   `detectors`: PAN/Aadhaar detection and validation
-   `scanner`: orchestration and incremental scan decisions
-   `storage`: database persistence and safe evidence handling
-   `api`: endpoints and request/response schemas
-   `dashboard`: scan controls, status, metrics, findings
-   `tests`: unit, integration, and connector tests

If the existing architecture differs, retain it and map these
responsibilities to existing modules.

## 6. File discovery and extraction

### 6.1 Initial supported file formats

Prioritize formats that can be reliably demonstrated:

-   `.txt`
-   `.csv`
-   `.log`
-   `.pdf` (text-based PDFs)
-   `.docx`
-   `.xlsx`
-   `.xls` only if the current project supports it reliably
-   `.pptx` if already available and practical
-   `.pst` / `.ost` through a verified archive parser

Do not treat an unsupported or encrypted file as successfully scanned.
Record an explicit status such as `unsupported`, `encrypted`,
`extraction_failed`, or `access_denied`.

### 6.2 Extraction requirements

-   Extract text without changing the original source file.
-   Do not execute files, macros, scripts, or embedded content.
-   Apply file-size and processing-time limits configurable through
    settings.
-   Handle corrupt, password-protected, encrypted, empty, and
    unsupported files safely.
-   Do not follow symbolic links by default; prevent directory traversal
    and accidental scans outside configured roots.
-   Avoid loading very large files entirely into memory where streaming
    or chunked processing is possible.
-   For PDFs, distinguish text-based PDFs from image-only PDFs. Mark
    image-only PDFs as `ocr_required` or `not_processed`; OCR is not a
    Phase 1 requirement unless already implemented.
-   For PST/OST, record archive and message-level extraction errors
    without failing the entire scan.

### 6.3 File filtering

Provide configurable exclusions for:

-   Directories
-   File extensions
-   Maximum file size
-   Temporary/system folders
-   Known binary formats

Do not silently skip files. Track skip reasons and counts.

## 7. PAN and Aadhaar detection

### 7.1 PAN

Typical Indian PAN structure:

-   Five uppercase letters
-   Four digits
-   One uppercase letter

Regex candidate pattern:

``` python
PAN_PATTERN = r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"
```

### 7.2 Aadhaar

Aadhaar is a 12-digit number. Text may contain spaces or hyphens between
groups.

A starting candidate pattern:

``` python
AADHAAR_PATTERN = r"(?<!\d)(?:\d{4}[\s-]?){2}\d{4}(?!\d)"
```

These patterns find candidates; they do not prove that a number is a
genuine issued identity number. Add suitable validation and contextual
checks where possible. Avoid treating every 12-digit sequence as
confirmed Aadhaar.

### 7.3 Detection behavior

-   Normalize text carefully while preserving enough context for
    validation.
-   Detect multiple matches in one file.
-   Avoid duplicate counts caused by overlapping text chunks.
-   Keep detection type, count, validation outcome, and minimal
    evidence.
-   Mask candidate values before persistence or display.
-   Do not write complete candidate numbers to logs.
-   Make patterns and validation rules configurable and unit-tested.
-   Label findings accurately as `candidate`, `validated`, or
    `unverified`; do not overstate certainty.

### 7.4 Privacy and security

PAN and Aadhaar are highly sensitive identifiers. Use synthetic demo
data only.

-   Never use real customer or employee identity numbers in
    development/demo fixtures.
-   Encrypt secrets and sensitive stored data at rest where supported by
    the existing environment.
-   Use TLS for network connections.
-   Restrict source credentials and scan permissions.
-   Do not collect more content than necessary.
-   Do not retain extracted document text after detection unless
    explicitly required and approved.
-   Provide configurable retention/deletion for scan evidence and logs.
-   Ensure logs contain no raw PAN/Aadhaar values or passwords.

## 8. Incremental scanning

Implement or verify incremental scanning using a stable file identity
and metadata.

Suggested metadata:

-   Source ID
-   Normalized file path or remote path
-   File size
-   Last modified timestamp
-   Optional content hash
-   Last scan status
-   Last scanned timestamp
-   Extractor/detector version

Expected behavior:

1.  New file: scan it.
2.  Existing file with unchanged metadata: skip it, unless a forced full
    scan is requested.
3.  Modified file: scan it again.
4.  File deleted or no longer accessible: update its state; do not
    report it as a current accessible file.
5.  Forced scan: reprocess files even if unchanged.

Metadata alone can miss changes on systems with unreliable timestamps.
Use a content hash when appropriate and affordable. Make the trade-off
explicit. Ensure remote FTP/SFTP metadata limitations are handled
safely.

## 9. Database model guidance

Adapt existing models. A minimal relational design could include:

### `data_sources`

-   `id`
-   `name`
-   `source_type` (`local`, `mounted_share`, `ftp`, `sftp`,
    `pst_archive`, etc.)
-   `connection_config` (secrets must be referenced securely, not stored
    as plaintext)
-   `enabled`
-   `created_at`
-   `updated_at`

### `scan_jobs`

-   `id`
-   `source_id`
-   `status` (`queued`, `running`, `completed`, `completed_with_errors`,
    `failed`, `cancelled`)
-   `started_at`
-   `completed_at`
-   `files_discovered`
-   `files_scanned`
-   `files_skipped`
-   `files_failed`
-   `error_summary`

### `file_records`

-   `id`
-   `source_id`
-   `file_path` or safely stored remote path
-   `file_name`
-   `extension`
-   `size_bytes`
-   `modified_at`
-   `content_hash` (optional)
-   `last_scan_status`
-   `last_scanned_at`

### `findings`

-   `id`
-   `scan_job_id`
-   `file_record_id`
-   `detector_type` (`PAN`, `AADHAAR`)
-   `match_count`
-   `validation_status`
-   `masked_evidence` (optional and minimized)
-   `created_at`

Add indexes for source, scan job, file identity, detector type, and
timestamps as appropriate. Use transactions and constraints to prevent
duplicate or inconsistent records.

Do not persist raw identity numbers by default.

## 10. API expectations

Use the existing API conventions. If the project uses FastAPI, suitable
endpoints may include:

-   `GET /health`
-   `GET /sources`
-   `POST /sources`
-   `POST /sources/{source_id}/validate`
-   `GET /sources/{source_id}`
-   `POST /sources/{source_id}/scans`
-   `GET /scans`
-   `GET /scans/{scan_id}`
-   `GET /scans/{scan_id}/progress`
-   `GET /findings`
-   `GET /dashboard/summary`

Requirements:

-   Validate all inputs.
-   Do not return credentials or secrets in API responses.
-   Add pagination and filters to findings.
-   Return clear, safe error messages.
-   Prevent arbitrary path scanning: only scan explicitly configured and
    authorized roots.
-   Protect state-changing endpoints with the project's existing
    authentication/authorization approach.
-   Do not expose internal stack traces to users.

## 11. Connector requirements

### Local and mounted folders

-   Validate that the configured root exists and is accessible.
-   Scan only within the configured root.
-   Support recursive scanning with safe exclusions.
-   Report permission errors per file/folder and continue where
    possible.

### SMB/CIFS, NAS, NFS

For the MVP, mounted shares are acceptable.

-   Validate mount path and read permissions.
-   Show the configured source type and actual access method.
-   Document that the operating system must mount the share before
    scanning if no native connector exists.
-   Do not store SMB passwords in plain text or command-line arguments.

### FTP/SFTP

-   Use secure SFTP where supported; FTP is unencrypted and should be
    clearly identified as such.
-   Support host, port, username, authentication method, and configured
    remote directory.
-   Prefer SSH key authentication for SFTP when practical.
-   Verify host keys for SFTP; do not disable host-key verification in
    production.
-   Apply connection/read timeouts and retry limits.
-   Download to a controlled temporary directory or stream content
    safely.
-   Clean up temporary files on success and failure.
-   Do not log passwords, private keys, or full sensitive file contents.
-   Use read-only credentials wherever possible.

### Endpoint agent

If an agent exists:

-   Verify supported operating systems and installation/run
    instructions.
-   Agent scans only approved directories.
-   Agent sends scan metadata and masked findings securely to the
    central service.
-   Use authenticated communication and a unique agent identity.
-   Handle network outages with a safe retry strategy.
-   Do not implement remote command execution or arbitrary file
    collection.

### PST/OST

-   Verify actual parser support and platform dependencies.
-   Extract message body and supported attachment text where practical.
-   Preserve source archive and message references without exposing
    email contents in the UI.
-   Record unsupported/corrupt archives as errors.
-   Clearly document OST limitations if the chosen parser cannot read
    the relevant format.

## 12. Dashboard requirements

A simple, clean dashboard is sufficient. Avoid spending time on
decorative design.

### Summary cards

-   Total sources
-   Total files discovered
-   Total files scanned
-   Files with sensitive findings
-   PAN candidates
-   Aadhaar candidates
-   Scan errors

### Main sections

1.  **Data Sources:** name, type, connection status, last scan, action
    to validate/scan.
2.  **Scan Jobs:** source, start time, status,
    discovered/scanned/skipped/failed counts.
3.  **Findings:** masked file path, source, detection type, match count,
    validation status, scan date.
4.  **Scan Details:** progress, errors, and per-file outcomes.

Include empty states, loading states, and readable error messages. Never
expose full PAN/Aadhaar values.

## 13. Demo data and acceptance scenarios

Create synthetic files containing clearly fake, non-issued test
identifiers. Label the fixtures as test data.

Suggested demo folder:

``` text
demo_data/
  hr/
    employees.txt
    employee_records.csv
    employee_details.docx
  finance/
    tax_records.xlsx
    customer_notes.txt
  documents/
    sample_text_pdf.pdf
    image_only_sample.pdf
  archives/
    sample_mail_archive.pst   # only if a valid test archive is available
```

Do not invent a real-looking identity number that could belong to a real
person. Use clearly designated test fixtures and ensure they cannot be
mistaken for real records.

### Acceptance criteria

The MVP is ready for internal review when:

-   [ ] Application starts using documented setup instructions.
-   [ ] User can configure a local folder source.
-   [ ] User can validate and scan the folder.
-   [ ] Supported file formats are extracted correctly.
-   [ ] PAN candidate detection works on synthetic test fixtures.
-   [ ] Aadhaar candidate detection works on synthetic test fixtures.
-   [ ] False positives and validation status are represented honestly.
-   [ ] Findings and scan statistics persist in the database.
-   [ ] Dashboard displays scan totals and masked findings.
-   [ ] Unsupported, encrypted, corrupt, and inaccessible files receive
    clear statuses.
-   [ ] Incremental scan skips unchanged files and rescans changed/new
    files.
-   [ ] Mounted SMB/NAS/NFS path works, or its limitation is explicitly
    documented.
-   [ ] SFTP connector works against a test server, or its limitation is
    explicitly documented.
-   [ ] FTP behavior is clearly identified as insecure transport if
    used.
-   [ ] PST/OST capability is verified with a valid sample archive, or
    limitations are documented.
-   [ ] Logs and UI do not expose raw identity values or credentials.
-   [ ] Tests pass and no existing working functionality has regressed.

A feature that is not tested must be marked **not verified**, not
complete.

## 14. Suggested implementation priority

Given the short delivery window, work in this order:

### Priority 0 --- Understand and protect the existing POC

-   Inspect repository and run existing application/tests.
-   Record current capabilities.
-   Identify broken setup steps and blockers.
-   Preserve working code.

### Priority 1 --- Complete the end-to-end core

-   Local folder source
-   File discovery
-   Text extraction for TXT/CSV/PDF/DOCX/XLSX
-   PAN/Aadhaar candidate detection
-   Secure persistence
-   Summary dashboard and findings list

### Priority 2 --- Demonstrate source coverage

-   Mounted SMB/NAS/NFS path
-   SFTP connector
-   FTP connector if already implemented and safe to demonstrate
-   Scanner drop folder (as a configured folder source)

### Priority 3 --- Verify advanced Phase 1 items

-   Endpoint agent
-   PST/OST extraction
-   Incremental scanning
-   Error handling and scan history

Do not sacrifice a reliable end-to-end demo to show many half-working
connectors.

## 15. Test strategy

Add tests for:

-   PAN pattern positive and negative cases.
-   Aadhaar pattern positive and negative cases, including
    spaces/hyphens.
-   Validation and false-positive behavior.
-   Multiple matches in a single file.
-   Masking and ensuring raw identifiers do not appear in logs/API
    output.
-   Each supported extractor.
-   Corrupt, encrypted, empty, and unsupported files.
-   Directory traversal and symlink protections.
-   Permission-denied paths.
-   Incremental scan: new, unchanged, modified, deleted/inaccessible
    files.
-   Connector timeout, authentication failure, and unavailable server.
-   API validation, pagination, and authorization.

Use temporary directories and synthetic fixtures. Connector integration
tests may be optional when external test servers are unavailable, but
the limitation must be documented.

## 16. Configuration and developer experience

-   Provide `.env.example` with non-secret placeholders only.
-   Never commit `.env`, passwords, private keys, or real customer data.
-   Document database setup/migrations and how to run backend, agent,
    and frontend.
-   Pin or constrain dependencies appropriately.
-   Add structured logs with scan/source/job IDs.
-   Add configurable limits for file size, timeouts, concurrency,
    exclusions, and temporary storage.
-   Make failures actionable without exposing sensitive data.

## 17. Expected Cursor deliverables

At the end, provide:

1.  A concise summary of the existing project architecture.
2.  A list of implemented changes and exact files modified.
3.  A feature matrix: `Working`, `Partially working`, `Not implemented`,
    `Not verified`.
4.  Setup and run commands for a clean local environment.
5.  `.env.example` updates, if needed.
6.  Database migration instructions.
7.  Test commands and actual test results.
8.  Demo walkthrough with exact steps.
9.  Known limitations and risks.
10. Recommended next steps after the client demo.

Do not claim completion based only on code generation. Run the
application and tests where the environment permits, and report what was
actually executed.

------------------------------------------------------------------------

# First task for Cursor

Start by inspecting the existing repository. **Do not modify files
yet.**

Return: - The project structure and current stack. - How to run the
existing application and tests. - Which Phase 1 features are already
implemented, with file references. - Which features are incomplete or
missing. - Any blockers to demonstrating the MVP by 1 December 2026. - A
minimal, prioritized implementation plan.

Wait for review of that assessment before making broad changes. After
approval, implement the MVP incrementally while preserving existing
working functionality.
