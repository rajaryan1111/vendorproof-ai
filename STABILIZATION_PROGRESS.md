# Local stabilization audit

Baseline `dbebebd`, clean working tree on `codex/interactive-workspace-walkthrough`. This branch previously generated a Vercel deployment automatically on Git push. Keep the checkpoint local unless a deployment-free push is confirmed without changing hosting settings.

## Application map and acceptance

The private React router calls FastAPI for session, dashboard, supplier directory/detail/editor, documents, extraction attempts, verification policies and runs, findings, exceptions and organization membership. Six PostgreSQL migrations connect these records to the organization and retain version history. A private filesystem stores PDF bytes. The worker claims queued attempts, runs native text extraction or bounded OCR and supplies page-cited reports to deterministic verification. Assignment, correction, comparison and reviewer decisions preserve history. Public routes serve fictional exhibits and a date calculator. The public-only backend has no private intake.

Acceptance uses temporary PostgreSQL, loopback API and frontend, the repository's private and public browser workflows at 390, 768, 1024 and 1440 pixels, failure-path regressions, migrations and existing quality checks. Use only generated documents.

## Findings and corrections

| Priority | Reproduced failure | Correction and regression |
|---|---|---|
| P1 | A disk sync error left an untracked private file after upload failed. | Exclusive creation preserves existing files. Failure during writing or syncing removes only the newly created object. Queue and version metadata are written inside the transaction before the final storage operation. A simulated write failure rolls back the replacement and leaves the previous PDF downloadable. |
| P1 | Two quickly selected evidence citations wrote into one shared display. The last network response could replace the excerpt the reviewer had just selected. | Verification and exception views now keep each response next to its citation and check the returned digest and page. Out-of-order responses and mismatched source identities have regressions. |
| P2 | A failed attempt-detail request left the previously selected extraction on screen. Failed history loading also continued to say “Loading”. | Both raw and reviewer views clear obsolete results. Failed history shows an unavailable state with retry. Component tests reproduce failure and recovery. |
| P2 | A missing stored file or unavailable database produced a generic 500. | An unavailable database or storage service returns 503. A stored record whose file is missing returns 409 without a download header. Liveness remains available during database failure. |
| P2 | Exactly 20 documents offered navigation to an empty next page, which incorrectly said the supplier had no documents. | Check for one additional scoped record. The detail page consumes the result, while legacy API callers still get a list. Tests cover 20 and 21 documents and session expiry. |

## Inventory and verification boundary

| Existing surface | Local checks |
|---|---|
| Provisioning, workspace and organization | Provisioned synthetic workspaces, successful and rejected login, expired session, logout, account lookup, role changes, suspension/reinstatement, session revocation, read-only roles, tenant-scoped failures and membership audit. Self-registration and token refresh are outside the implemented workflow. |
| Dashboard and supplier records | Counts, pending work, recent activity, create/edit/reopen, directory search and filters, sorting, pagination, archive, empty views and reconciliation after review. Supplier names are labels, with UUID identity. The application exposes no supplier restore action. |
| PDFs and storage | PDF intake, replacement, archive, private downloads, wrong type, invalid filename, empty, corrupted, oversized, encrypted and zero-page PDFs, duplicate bytes and concurrent small uploads. Scanner ingress verified with a harmless synthetic signature. No public image intake. |
| Processing and worker | Native, mixed, scanned, rotated and long documents, uncertain fields, source offsets, retries, interrupted work, outdated or missing data, version matching and worker claim exclusivity. Fixed challenge recovered 37/42 exact cited fields across 24 synthetic PDFs, with 0/158 spurious absent fields. Packet targets 17/17. Separate boundary set 18/20. |
| Verification and resolution | Policy versions, date and name handling, placeholders and unsupported fields, missing, duplicate and conflicting documents, grounded findings, opening evidence, reviewer assignment, controlled drafts, supplier-request download, replacement comparison, dismissal/resolution and history. The live evidence-note export is a public sample workflow. The private export is a supplier correction request. |
| Public demo and date calculator | All four walkthrough steps, file selection and drag/drop, validation, local sample fingerprints, citations, downloads, fixture selection, browser history, refresh, missing/unavailable states. Live verification in this audit means a loopback server. Calculator checked with and without JavaScript across a leap-day boundary, invalid input and retry. |
| Data model, operations and UI | Inspected 38 API operations on 30 paths and six migrations, scoped queries and foreign keys, versioned records, private routes, storage permissions, generic errors, secret handling, origin checks and logging. Disposable migration, encrypted backup/restore, synthetic reconciliation, local HTTPS, work queue and recovery checks. Private browser widths 390/768/1024/1280/1440, public walkthrough widths 390/768/1024/1440. Keyboard skip navigation and horizontal overflow are covered. |

## Reproduction and remaining checks

From the repo root, run backend, worker and frontend in separate terminals as documented in README. For a prepared development workspace:

```sh
(cd backend && uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log)
(cd backend && uv run --locked python -m app.intelligence.worker)
(cd frontend && npm run dev -- --host localhost --port 5173)
```

Use `http://localhost:5173` for the private workspace, `/demo` for the fictional walkthrough and `/coverage.html` for the date calculator. The private API and worker must use the same local database and storage. The audit created fresh socket-only PostgreSQL instances and removed their data directories after testing.

Manual boundaries: this Mac cannot execute the Linux production namespace probe. The public-only entry point rejects private routes under local test. Hosted permission settings, external databases, live private documents and a production load test were outside this run. A hard system crash between filesystem persistence and database commit can still leave an unreferenced private object. Reconcile storage against a consistent database snapshot before deleting anything. Encrypted backup/restore verifies database-referenced files. Real supplier accuracy and assistive-technology usability beyond the automated keyboard and browser checks require separate validation.

## Final checkpoint

- Full local pytest gate passed **144 tests**, zero skips, six dependency deprecation warnings, 100.24 seconds. This included the full private supplier lifecycle at five widths, the public walkthrough at four widths and the calculator in two browser modes. The six-file encrypted restore drill passed.
- Frontend passed **42 tests in 11 files**, ESLint, TypeScript and Vite production build. Python compilation, Ruff lint/format over 70 files and Pyright on both changed backend application modules passed.
- Semgrep's published Python and React rules returned zero findings on the final backend app and frontend sources. npm audit and pip-audit found no known vulnerabilities in the checked versions. Redacted Gitleaks history scan found no leaks across 39 existing commits. The tracked-files secret check and staged diff were checked before commit.
- On the isolated synthetic dataset, 15 reads per operation gave local median queue, directory, dashboard and comparison times of 2.3, 2.9, 4.1 and 3.4 ms. These measurements exclude production network and multi-tenant load.
- Save the commit on the existing branch. A GitHub push previously built an automatic Vercel preview. No deployment-safe push route has been established, so publishing is deferred. No hosting configuration or production service was accessed or changed.
