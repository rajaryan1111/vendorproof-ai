# VendorProof AI Test Plan

**Status:** Milestone 1 tests exercise health, request IDs, allowed and denied origins, safe 404 responses, and dashboard loading, failure and retry. Phase 1 and Phase 2 acceptance tests now run locally.

## Executable Phase 1 gate

Run the README quality commands. Pytest covers API and SQL transactions through real PostgreSQL, role/tenant denial, PDF validation and replacement, session revocation, and clean migration/rollback. Playwright drives Chrome against Vite and Uvicorn, checks required fields, creates and edits a supplier, uploads a synthetic PDF, retrieves its bytes, verifies outside-tenant denial, restarts the API and signs out. Vitest covers API connection-state recovery.

## Test layers

- **Backend unit:** domain validation, tenant-scoped services, normalization/rules, state transitions, audit event creation, and error mapping with isolated dependencies.
- **API integration:** FastAPI requests against disposable PostgreSQL/migrations; authentication, role/tenant enforcement, supplier CRUD, upload metadata, and error contracts.
- **Frontend component:** Vitest and React Testing Library for forms, status rendering, evidence links, accessibility-relevant interactions, and loading/empty/error states.
- **Frontend integration:** API-bound flows for supplier creation, upload status, verification review, and permission failures using controlled test services.
- **Security:** unauthenticated access, cross-tenant IDOR attempts, role escalation, upload spoofing/oversize/path traversal, stored XSS payloads, rate limits, and sensitive-data redaction.
- **Document processing:** synthetic PDFs/images for text/OCR, malformed inputs, empty/unreadable pages, provenance coordinates, and idempotent retries.
- **AI evaluation:** versioned synthetic set measuring field extraction, evidence localization, abstention, contradictions, prompt injection resilience, latency, and cost (see MODEL_PLAN.md).
- **Regression:** retain each fixed defect as a focused test; migrations are tested from a clean database and from the previous supported schema.
- **End-to-end:** Playwright covers authenticated tenant setup, supplier/document flow, human review, and audit visibility when those phases exist.

## Requirements mapping

| Requirement | Verification |
|---|---|
| FR-001, FR-009 | API and UI persistence tests; dashboard counts equal tenant-scoped records |
| FR-002, FR-003 | upload validation, storage authorization, metadata association, lifecycle tests |
| FR-004, FR-005 | schema/provenance tests and deterministic comparison evaluation |
| FR-006, FR-007 | permission, state transition, immutable history and attribution tests |
| FR-008, FR-011, SEC-001–SEC-006 | authentication, role, tenant boundary, and negative API tests |
| FR-010 | draft generation, evidence references, editability, and no-send-without-human-action tests |
| NFR-002, NFR-005 | provenance navigation tests and accessibility checks on core workflows |
| NFR-001, NFR-003, NFR-004, NFR-006, NFR-007 | security tests, retry/idempotency checks, maintainability review, measured performance, and retention/deletion verification |

## Phase 1 acceptance gate

- **TEST-001 Setup:** documented local setup starts the app and PostgreSQL from a clean checkout.
- **TEST-002 Migration:** Alembic upgrades a clean database and reports current revision.
- **TEST-003 Authentication:** authentication succeeds for a configured user and rejects invalid/unauthenticated requests.
- **TEST-004 Authorization:** role checks and tenant isolation are verified for allowed and denied operations, including guessed IDs.
- **TEST-005 Suppliers:** supplier records persist and are visible only within their tenant.
- **TEST-006 Upload safety:** valid uploads persist safely and associate to the correct supplier/tenant; invalid signatures, unsupported types, and oversized files are rejected without partial records or public exposure.
- **TEST-007 Dashboard:** dashboard reads persisted records and handles empty, loading, and failure states.
- **TEST-008 Quality checks:** relevant backend/frontend tests, lint, and type checks pass; exact commands and results are recorded in MEMORY.md.
- **TEST-009 Data hygiene:** no actual supplier documents or secrets are present in fixtures or repository history.
- **TEST-010 AI provenance:** each extraction candidate references source evidence or abstains; malformed and unsupported model output is rejected (AI-001, AI-004).
- **TEST-011 Deterministic verification:** versioned normalization and checks return correct match/conflict/missing/expiry states on labeled synthetic cases (AI-002).
- **TEST-012 Human authority:** model responses cannot change supplier approval/payment state and ambiguous inputs enter review (AI-003).
- **TEST-013 Evaluation:** quality, limitations, sample sizes, latency, and costs are recorded for a versioned evaluation set (AI-005).

## CI gate

GitHub Actions should install from pinned/locked project dependencies, run backend and frontend tests, lint and type checks, validate migrations, and scan dependencies/secrets using chosen maintained tools. CI must fail on errors; do not suppress failures. Select concrete commands when project configuration is introduced in Phase 1. No CI workflow exists yet.

## Phase 2 quality gate

Run the backend suite with Tesseract English data, Chrome and a disposable migrated PostgreSQL database as described in README. Include evaluation/ in Python lint, compile and format checks. The suite checks corpus extraction, real OCR, malformed files, source integrity, provider errors, uncertainty, prompt-like content, exact report permissions, repeated requests, history preservation, lease recovery and cross-tenant rejection. Browser acceptance uploads a synthetic scan, runs the local worker, opens the report and checks classification before the Phase 1 persistence and logout assertions. Vitest covers literal rendering of untrusted evidence. Rerun evaluation.v1.measure to compare CER, WER, classification, abstentions and provenance against the versioned results.

## Phase 3 acceptance and measurements

The full pytest suite includes PostgreSQL migration of Phase 1 and Phase 2 rows, API authorization, idempotency, policy and rule version changes, stale reviews, terminal decisions, audit immutability, and exact source access. Live Chrome acceptance retains the earlier supplier, upload and extraction workflow, then configures policy, detects a match and conflict, checks an expired policy, missing agreement and degraded page, resolves a source span, and records a dismissal as a reviewer. It verifies foreign-tenant denial and persistence after restarting both API and web processes.

verification_v1 labels one target rule and outcome per synthetic case. Positive means the target calls for review, including insufficient evidence. Precision and recall are computed per target rule. False-positive and false-negative rates use the negative and positive target denominators. Localization checks document, page and exact segment slice against the labeled value. Review workload counts all review-required findings across all cases, including secondary rules. Timings cover the pure comparison function, excluding PDF extraction, SQL and UI. These are designed regression cases, not representative supplier samples.

### Synthetic verification baseline

| Target rule | Review targets detected | Negative targets correctly cleared | Precision | Recall |
|---|---:|---:|---:|---:|
| name | 3/3 | 2/2 | 100% | 100% |
| bank_holder | 2/2 | 1/1 | 100% | 100% |
| identifier | 1/1 | 2/2 | 100% | 100% |
| address | 1/1 | 1/1 | 100% | 100% |
| incorporation_date | 1/1 | 1/1 | 100% | 100% |
| expiry_date | 5/5 | 1/1 | 100% | 100% |
| requirement | 4/4 | 2/2 | 100% | 100% |
| classification | 1/1 | 1/1 | 100% | 100% |
| extraction | 1/1 | 1/1 | 100% | 100% |
| within_document | 1/1 | 1/1 | 100% | 100% |
| page_quality | 1/1 | 1/1 | 100% | 100% |
| comparison | 1/1 | 1/1 | 100% | 100% |
| issue_date | 1/1 | 1/1 | 100% | 100% |
| date_order | 1/1 | 1/1 | 100% | 100% |

All 41 exact target outcomes matched. FP 0/17, FN 0/24. The 11 intended abstentions count as targeted review decisions. All 39 value references matched the labeled document, digest, attempt, page and exact source slice. Evaluation generated 52 review-required findings across all rules; that count includes secondary findings outside the targeted label. Recorded execution time is available in the results JSON.

## Phase 4 resolution regression

`tests/test_resolution.py` exercises tenant and role boundaries, concurrent assignment, reassignment, inactive sessions, stable queue pagination, archival, immutable history, draft revisions and allowed text, stale decisions and legacy-route protection. Correction tests exercise request replay, invalid bytes, hash mismatch in the worker, corrected replacement, comparison reuse and explicit sign-off. Migration tests carry a real legacy review across revision 004 and exercise safe downgrade and refusal to discard new membership state.

`Exceptions.test.tsx` covers queue filters and ordering, assignment, confirmed decisions, editing and preview, role-aware forms, linked upload requests and error feedback. Chrome acceptance assigns a bank-holder conflict, saves and edits a draft, replaces the cited synthetic bank PDF, runs the worker, compares the successor run and records a human resolution. It checks access from a second workspace, archived evidence and persistence after restarting the API and frontend.

## Phase 5 release checks

The backend suite includes synthetic ClamAV detection and outage, fail-closed configuration, concurrent uploads and exclusive job claiming, migration round trips, retention inventory, encrypted backup expiry and recovery, a loopback TLS frontend/API test, and desktop and mobile Chrome workflows. The recovery test verifies the supplier, PDF bytes, extraction report, immutable verification run, assignment, resolution, saved drafts and outside-tenant denials in the restored application. The desktop acceptance also checks tablet layout and keyboard navigation. Linux runs a real namespace initialization probe. macOS checks that production settings reject an unsupported host.

Run the commands in README with the separate disposable database. GitHub Actions uses the locked dependencies, production bundle, static checks, complete tests, dependency audits and tracked-file credential scan. Request metrics and small-sample performance evidence are in MEMORY.md. Live DNS, certificate issuance, production signatures, host permissions, alert delivery and offsite recovery require the approved host.

Final audit coverage includes member administration, concurrent-state preconditions, session invalidation, tenant denial and refusal of workspace requests on the data-free hosting check. Vitest verifies that sign-in withholds credentials on an unavailable database or a validation-only response. Set VP_BROWSER_CAPTURE_DIR to a private output directory when running the Chrome test to capture synthetic screenshots.

## Public review desk

The PDF replay regression generates the four fixed exhibits in a temporary directory, runs the same page reader, OCR, field extractor and verification rules used by the worker, and compares the resulting findings, source slices and PDF digests with the published packet. Expected bank-holder outcomes are conflict for the original, insufficient evidence for the scan and an exact match for the correction. Frontend tests cover reviewer choice, switching editions, deep links, failed fingerprint requests and preserving source text when marking a difference.

Chrome rehearsal at 1280 and 390 pixels checked all three cases, PDF links, valid hashes, substituted bytes, earlier examples, the local tour and horizontal overflow. A separate private workspace rehearsal uploaded the registration and original bank letter, processed both and opened both authorized citations in the resulting conflict.

## Evidence trail and placeholder decisions

A paired bank-letter challenge tests withheld values, incomplete entries and legitimate names containing similar words. The original and new verifier were evaluated against the same twelve expected outcomes. Compare using the parameterized test in `backend/tests/test_verification.py`. For the full extraction and verification benchmarks and their limits, see MODEL_PLAN.md.

The evidence-trail integration suite uses real generated PDFs and a disposable database. It covers role and tenant denial, document and supplier archival, pagination, the latest attempt, digest mismatch, bounded Unicode source windows, numerical masking and neighboring OCR lines. React tests cover topic selection, private result pagination, failed requests and the distinction between unavailable text and absent label matches. Chrome checks on phone and desktop widths exercised the public incomplete-letter case and each retrieval topic. A separate signed-in local rehearsal verified both synthetic source documents and the protected PDF download.

## Final hackathon regression suite

`tests/test_hackathon_boundaries.py` covers cited table rows and ambiguous columns, an 80-page conflict, 81-page refusal, a separate 40-raster-page cap, timed-out OCR followed by readable native text, controlled readiness diagnostics and shared request admission. `tests/test_processing.py` exercises private intake through the worker to the final-page field. The role tests in `test_resolution.py` cover latest and superseded supplier handoffs, tenant scope and access roles. The private browser suite downloads the reviewer request at each of its four widths. Frontend tests cover temporary rate limits on both public tools and prevent downloading a live note after failure. Reproduce measured outcomes with `python -m evaluation.packet_limits` and `python -m evaluation.challenge_v2.measure` from the backend environment.
