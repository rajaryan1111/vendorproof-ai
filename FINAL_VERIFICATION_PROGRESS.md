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

## Final sign-off review

The follow-up started on the requested clean checkpoint `05cf107d487385c3cc67f02c513241718b983421` on `codex/interactive-workspace-walkthrough`. The outstanding checks concern Linux execution, recovery into a fresh database/object pair, screen-reader evidence and the synthetic scorer.

### Linux parser boundary

**Requires an external verification environment.** This review ran on macOS arm64. Checked Docker, Podman, Apple container, Colima/Lima, OrbStack, QEMU, UTM, VMware, Parallels, Tart, Multipass and local CI runner tooling. Both Docker socket paths were unavailable and the CLI symlink's executable was missing. A Docker Desktop data disk and old socket entries remain on disk. No running VM or supported executable was found to use them. The repository's Ubuntu CI configuration includes bubblewrap, but triggering a remote job falls outside this local-only review.

The intended boundary is the bubblewrap invocation in `app/intelligence/child.py`. The API/worker service accounts and their database connections are outside it. Only the selected input stream reaches the parser. The production command requests separate namespaces, dropped capabilities, read-only runtime/application mounts and writable temporary storage. CPU, Linux address-space and parent timeout settings are explicit. No per-parser process-count limit was found. Non-root identity, mount visibility, environment isolation, network denial, effective limits and cleanup under the production kernel remain unverified. Malformed, encrypted, empty-page, size/page-budget, timeout-handling and scanner checks on macOS provide application-level coverage. No malicious PDFs or sandbox escape probes were executed.

To close this gate, use a disposable Linux host with the release's non-root service identity, enabled unprivileged user namespaces, working bubblewrap, the release interpreter and OCR runtime. Run the Linux branch of `tests/test_operations.py::test_parser_deployment_boundary`. Independently inspect the running child identity, namespace and mount inventory, allowed environment names, effective limits, timeout/no-child-left-behind behavior and temporary cleanup with synthetic input. The existing startup probe alone cannot certify the whole boundary.

### Recovery and operational privacy

**Verified by a fresh-target drill.** An actual deferred PostgreSQL constraint rejected a new upload at commit after the file write. That case and the previous three file-write/cleanup interruptions produced four unreferenced files. A writer lock prevented inventory inspection during a potentially changing transaction. The source stayed private and intact. The encrypted backup and restore copied three committed document versions across two synthetic tenants into a fresh database/object pair. Two consecutive comparisons found zero missing, damaged, orphaned or unexpected objects. Both tenants downloaded their own bytes after a new login. Each received HTTP 404 for the other tenant's document. The restored inventory retained the archived original.

A second drill terminated restore after the database commit and before publication of the object directory. The database contained its restored schema, the directory remained unpublished, and retrying against that occupied database was refused. This is the documented manual boundary: isolate the incomplete target, retain it securely and retry on a fresh pair. No automated deletion is safe on the interrupted source. Reconciliation here means rebuilding verified state in the replacement pair; it does not reclaim source disk space. Hard process exits do not establish durability through device or power failure.

A failed CLI restore previously emitted an unhandled exception containing a fixture's private archive path. Recovery commands now report the operation, failure status and exception class. Raw database and encryption tool diagnostics stay out of CLI output. The regression test checks the full emitted JSON and nonzero exit on the same failure.

### Accessibility and independent evaluation

**Partially verified.** macOS reported UI scripting disabled. A dedicated Chrome window displayed the fictional walkthrough and moved keyboard focus to the upload heading. VoiceOver started, but the AppleEvent request for the focused phrase timed out (−1712). No private text or spoken phrases were recorded. Real VoiceOver speech, rotor order, spoken dialog/status announcements and PDF viewer accessibility still require a tester with working assistive-technology access.

Chrome accessibility snapshots were inspected in memory for landmarks, headings, names and states across the signed-in workflow and public walkthrough. Browser checks include required-field validation, directory column headers, keyboard navigation and source inspection, reviewer decisions and focus after dismissing the native archive prompt. The standard focus outline had a computed contrast of 2.21:1 against the dark sidebar. The sidebar now uses the existing pale green at 8.52:1 against that background. This targeted check does not establish sitewide contrast or WCAG conformance.

**Synthetic evaluation verified.** Scorer version 2 gave an ambiguous identifier credit from its conflict status alone. Version 3 requires the annotated pair of original values and their correct pages. Tests cover a wrong value, a wrong page and swapped ordering. The fixture and extractor stayed identical. Two independent runs per scorer version agreed on all non-timing outputs. Only the scoring-version label differed between versions. Each final run recovered 37/42 exact values with their annotated page and supported text span, 33/42 normalized values, 37/39 exact predictions, zero false positive literals on 157 absent slots, one correctly supported conflict, 23/24 document classes and 17/17 packet targets. Four exact date literals lacked the expected normalized date. Exact-literal and normalized scores measure different outcomes. Gold page and literal do not identify a unique physical occurrence of repeated text on the same page.

**Requires authorized real-world data.** Before any customer accuracy claim:

- Obtain permission for the specific purpose, fields, reviewers, storage location, retention and disposal. Minimize or redact personal data and protect the mapping to originals.
- Sample registration, tax, bank, insurance and agreement documents. Include native text, scans, low resolution, rotations, long annexes, unreadable pages and expired evidence.
- Split by supplier, issuer and template; keep versions and duplicates together. Freeze the engines, rules, scorer and decision date before opening the holdout.
- Have two independent reviewers label the class, field key, original literal, accepted normalization, page and physical span or box. Mark absent, unreadable, ambiguous and conflicting fields distinctly. Record each competing value and citation. Adjudicate disagreements before scoring.
- Publish per-field/class denominators, exact and normalized accuracy, citation localization, spurious/missed fields, abstentions, incorrect alerts and whole-document completion. Report uncertainty at supplier level. Validate confidence against empirical error before using it in a decision.

An additional Chrome DevTools accessibility-tree inspection found the expected heading on each of the four public steps. On the upload step Chrome exposed the named edition combobox and a polite live status. Sampled rendered text contrast ratios on that step were 16.15:1 for the heading, 6.97:1 for body text and 8.33:1 for the active step link. These are browser measurements; VoiceOver speech remains unconfirmed.

### Engineering checks and change inventory

The focused recovery, browser and scorer tests passed. The first broad run exposed a timing error in the new accessibility assertions: they could inspect the previous route while navigation was still pending. The assertions now wait for the destination heading before reading the tree. Required controls and expected outcomes were retained.

| Area | Files changed in the final sign-off review |
|---|---|
| Recovery and privacy | `backend/app/recovery.py`, `backend/tests/test_crash_recovery.py` |
| Accessibility | `frontend/src/style.css`, `backend/tests/test_browser.py`, `backend/tests/test_public_walkthrough.py` |
| Evaluation | `backend/evaluation/challenge_v2/corpus.py`, `backend/evaluation/challenge_v2/measure.py`, `backend/tests/test_intelligence.py` |
| Evidence | `FINAL_VERIFICATION_PROGRESS.md` |

The protected recovery tool operates across the entire database. After recovery, ordinary application users remain restricted to their own tenant. The existing operations procedure correctly describes fresh-target recovery and manual handling of abandoned staging, so no runbook change was necessary.

Final local regression: **152 backend tests passed** with zero skips and six dependency deprecation warnings in 100.81 seconds. **42 frontend tests passed** in 11 files. The 194 tests included the private workflow and public demo in Chrome at 390, 768, 1024, 1280 and 1440 px. ESLint, TypeScript, Vite production build, Python compilation, Ruff lint/format over 73 files and targeted Pyright passed. Pyright returned zero diagnostics. Semgrep ran 155 rules over 62 source files with zero findings or scanner errors. Python and npm dependency audits reported zero known vulnerabilities. Gitleaks checked local history with redaction, and the repository credential-signature check passed.

**Verdict: READY FOR CONTROLLED HACKATHON DEMONSTRATION.** Use fictional records and the tested local workflow for the private demonstration. Production parser isolation, assistive-technology sign-off and real supplier accuracy remain open. Hosting availability was outside this local review. No publishing, deployment, infrastructure changes or private supplier data were involved.
