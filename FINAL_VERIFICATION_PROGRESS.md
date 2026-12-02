# Final local verification

Started on clean branch `codex/interactive-workspace-walkthrough` at `d949183baff21356be7b71d84277dd77e9baf630`. Scope is the Linux parser boundary, crash consistency, keyboard/screen-reader behavior and evaluation methodology. All fixtures and test services stay local.

## Verification results, December 2, 2026

| Area | Local evidence | Remaining boundary |
|---|---|---|
| Production parser | Reviewed the validator, OCR subprocess, worker, production launcher and systemd profiles. Ran the macOS branch of the parser deployment test, bounded input and malformed/encrypted PDF tests, real ClamAV ingress test and worker timeout/retry regressions. | Linux execution unverified. This Mac has dangling Docker CLI/socket links and no available local Linux VM or container runtime. The macOS tests do not exercise Linux namespaces. No isolation setting was relaxed. |
| Crash recovery | A disposable Python process terminated abruptly at eight API/worker boundaries, plus one interrupted restore. A separate process inspected the committed state. Three private orphans were detected. Original bytes and queue state survived aborted replacement and archival. | Process death on a mounted volume was tested. Power failure, failed hardware and loss of an entire volume remain outside this evidence. |
| Accessibility | Chrome exercised private and public workflows at 390, 768, 1024, 1280 and 1440 px. Keyboard coverage includes sign-in, route/step focus, source inspection, upload, skip navigation and calculator submission. Source loading and result text use a persistent status region. | VoiceOver started against a dedicated local Chrome window. Speech/cursor readback timed out (AppleEvent −1712). No VoiceOver process remained after the check. Human listening, PDF reader interaction and complete assistive-technology sign-off remain open. |
| Evaluation | Two complete challenge runs produced equal non-timing output with Python 3.14.0, PyMuPDF 1.28.2 and Tesseract 5.5.3 on arm64 macOS. 37/42 annotated fields had both the exact literal and matching page/span text. 23/24 documents were classified correctly. | Generated development fixtures only. No independent customer holdout, ground-truth boxes or calibrated correctness probabilities. |

### Crash drill

| Interruption | Observed outcome |
|---|---|
| After enqueue, before file creation | Uncommitted document, archive update and queue row rolled back. Disk inventory remained clean. |
| During the write, after durable write before commit, during failed-write cleanup | Each injected exit left one unreferenced object. Database-visible documents and attempts stayed unchanged. Each discrepancy was counted. |
| During archive | The original stayed downloadable, with its original bytes and queue entry. |
| After the replacement commit, before the caller received the receipt | Two replays returned the same replacement ID and one queued attempt. Reuse with a different filename returned a conflict. Concurrent initial uploads sharing a receipt also produced a single document for that actor. |
| After the worker claim | The job remained in processing until the existing stale-claim threshold. The drill advanced its timestamp, observed the interrupted state, then retried. The retry respected backoff, ran once and returned the expected document ID and digest. |
| During restore, after unpacking and before database import | The destination object directory remained unpublished. A retry restored two verified versions. The three source orphans were absent from the restored inventory. Repeated reconciliation agreed and repeating restore against the occupied destination was refused. |
| Integrity checks | Deliberately missing, changed and symbolic-link objects were identified. Backup refused a symlink. A directory in place of an object was refused and its file descriptor was closed. |

The storage operator procedure is in `deploy/OPERATIONS.md`. Application retries use migration 007. A page reload loses the browser's pending receipt. Archived and superseded files still belong to the inventory. The reconciler reports counts without deleting evidence.

### Evaluation correction

The old scorer could omit an annotated positive when both the class slot manifest and extractor omitted its key. It also grouped a conflicting tax identifier with absent fields. The revised scorer separates 42 positives, 157 absent slots and one conflict. It counts outside-schema predictions against precision while keeping the expected slot denominator fixed. Observed results were 37/39 literal precision, five missed or incorrect positives, 0/157 false positives on genuinely absent slots, one correctly flagged conflict, and 17/17 packet targets. Of the 20 documents with annotated positives, 17 had every value correctly cited. See `MODEL_PLAN.md` for the future holdout and annotation protocol.

### Regression evidence

- Backend: 149 passed, zero skips, six dependency deprecation warnings in 108.96 seconds, using a disposable socket-only PostgreSQL cluster. Included real OCR, encrypted recovery, scanner ingress, signed-in local workflow, two-tenant access checks and loopback HTTPS.
- Private path: sign in, create/edit supplier, upload, process, inspect extraction, verify, inspect cited sources, assign reviewer, download correction request, replace document, review resolution and reopen history. Public path: all four steps, sample selection/validation, source and evidence-note downloads, live loopback verification, browser history and refresh. The calculator ran both with and without JavaScript.
- Frontend: 42 passed in 11 files. ESLint, TypeScript and Vite production build passed. Vite reported informational React Router module-directive warnings.
- Python compilation, Ruff lint and format (73 files) passed. Pyright checked the six changed application/evaluation modules with zero diagnostics.
- Source scans used the locally executed public Python and React Semgrep rule packs. No dependencies were installed. The application, database, evaluation data and browser sessions remained local.
- Git scope: existing branch only. No GitHub push, hosting dashboard access, deployment, resource provisioning or real supplier data was part of this audit.
- Follow-up browser assertions exercised both signed-in roles, source-region selection, keyboard reviewer actions and cancellation of an archive. All five private widths passed. On Chrome/macOS a closed select ignored the End key. Using native option type-ahead, Tab and Enter, the final public rerun passed all seven walkthrough/calculator cases in 11.22 seconds. Public walkthrough checks include console errors, failed requests, HTTP statuses and a request-path allowlist. The private checks track application console errors, uncaught errors and HTTP 5xx before the intentional restart.
- Semgrep ran 155 rules across 62 source files with zero findings. npm audit and pip-audit found zero known dependency vulnerabilities. Gitleaks ran with redaction, alongside the repository credential-signature check. No pre-commit configuration is present.

### Files in this checkpoint

| Area | Files |
|---|---|
| Private intake and operations | `backend/app/documents.py`, `backend/app/private_files.py`, `backend/app/intelligence/worker.py`, `backend/app/operations.py`, `backend/app/recovery.py`, `backend/migrations/versions/007_upload_retry.py` |
| Interface | `frontend/src/DocumentUpload.tsx`, `frontend/src/DocumentUpload.test.tsx`, `frontend/src/CitedSpan.tsx`, `frontend/src/WorkflowTour.tsx`, `frontend/src/workspace.tsx` |
| Evaluation and regression coverage | `backend/evaluation/challenge_v2/measure.py`, `backend/tests/conftest.py`, `backend/tests/test_crash_recovery.py`, `backend/tests/test_storage_failures.py`, `backend/tests/test_intelligence.py`, `backend/tests/test_browser.py`, `backend/tests/test_public_walkthrough.py` |
| Documentation | `FINAL_VERIFICATION_PROGRESS.md`, `SECURITY.md`, `deploy/OPERATIONS.md`, `DESIGN.md`, `MODEL_PLAN.md` |
