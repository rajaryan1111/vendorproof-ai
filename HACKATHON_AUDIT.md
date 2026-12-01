# Judge review

## Starting position

Baseline 94faff5 contains all previous phase branches. This assessment was recorded before implementation. Scores are engineering judgments, not judging results or customer measurements.

| Category | Initial | Basis |
|---|---:|---|
| Problem relevance and impact | 12/15 | Concrete payment and renewal decisions. No measured customer impact. |
| Innovation and differentiation | 9/15 | Source spans, abstention and version comparison are demonstrable. Public examples cover one file pair. |
| AI and technical implementation | 13/20 | Working offline OCR and grounded rules. Original extraction corpus has 11 PDFs and misses the degraded insurance scan. |
| UI and product quality | 8/15 | Review desk is legible. Directory lacks triage context, uploads use a basic file picker and the dashboard gives counts without a next action. |
| Reliability and engineering | 12/15 | Executable correction and recovery drills. Previous browser suite exercises two viewport widths. |
| Security and scalability | 7/10 | Role-scoped citations, fail-closed cloud intake and isolated production parser. Load capacity remains unmeasured. |
| Demo and presentation readiness | 7/10 | Public interaction and private workflow exist. The richest correction story lives in a test. |
| **Total** | **68/100** | |

## Priorities

| Priority and location | Problem and consequence | Intervention and acceptance check |
|---|---|---|
| P1 · backend/app/suppliers.py and frontend/src/workspace.tsx | Directory rows say little about unfinished reviews; a reviewer must open each supplier. | Derive current work from tenant-scoped records and test search, sorting, pagination and isolation. |
| P1 · frontend/src/workspace.tsx and backend/app/documents.py | The local upload flow gives limited feedback; the original does not explain the next processing step. | Improve file selection, validation and truthful upload/processing states. Test invalid and accepted uploads. |
| P1 · backend/app/intelligence/pages.py and backend/evaluation | A degraded scan can lose its heading and fields. Existing data give little evidence about rotation or new templates. | Exercise a separate stress corpus, verify source coordinates, measure accuracy and report remaining failures. |
| P2 · backend/tests/test_browser.py and HACKATHON.md | A judge cannot easily reproduce the full corrected-document story. | Package a repeatable synthetic rehearsal through ordinary product paths; verify final evidence and human decision. |
| P2 · frontend/src/Exceptions.tsx and frontend/src/Verification.tsx | Dense findings, metadata and history compete with the review action. | Improve navigation, decision hierarchy and accessible interaction. Check four display widths. |
| P2 · backend/app/verification/api.py | Verification is bounded to 30 active originals, and raw PDF storage requires an approved host. | Preserve explicit limits, test boundary behavior and explain hosted capabilities. |

## Reassessment

| Category | Initial | Final | Evidence or outstanding question |
|---|---:|---:|---|
| Problem relevance and impact | 12/15 | 13/15 | Published buyer requirements establish real pain. Pilot time saved remains unmeasured. |
| Innovation and differentiation | 9/15 | 11/15 | A judge can follow an exact field from a disputed document through correction and human sign-off. Duplicate bytes cannot independently corroborate a fact. |
| AI and technical implementation | 13/20 | 16/20 | 35 of 42 annotated fields recovered exactly with a source, up from 22. Known document headings can corroborate rotated scans. Layout generalization remains limited. |
| UI and product quality | 8/15 | 11/15 | Reviewer worklist, filters, file drop, transfer and server feedback, open-findings filter, attributed history and export of confirmed public evidence. User task time has yet to be observed. |
| Reliability and engineering | 12/15 | 14/15 | Browser correction and restart rehearsal repeated at 390, 768, 1280 and 1440 px. An acted-on case stays visible until someone closes it. |
| Security and scalability | 7/10 | 8/10 | Scope tests cover cross-tenant worklist access and auditor reason redaction. Rotation retries are bounded; throughput on large organizations still needs measurement. |
| Demo and presentation readiness | 7/10 | 9/10 | Rehearsal files use the browser test's real inputs. Source-backed public handoff, timed speaker guide, offline replay and reset instructions. |
| **Total** | **68/100** | **82/100** | Internal assessment against the same rubric. |

### Release evidence

- Local release suite passed 118 tests. It exercised uploads, processing, exception assignment, correction, explicit resolution, isolation and recovery using disposable PostgreSQL. Six Python dependency deprecation warnings were emitted.
- Frontend passed 34 tests, ESLint, TypeScript and production build. Python compilation, Ruff lint and formatting passed; Pyright passed on the OCR, schema, worker and supplier modules. Semgrep Python and React rules found no blocking result in the scanned application paths.
- An earlier upload credited identical bytes three times as corroboration. A regression now checks a duplicate warning, zero self-matches, and one comparison when independent evidence arrives.
- The synthetic extraction challenge records every miss and its denominator in [the paired evaluation](MODEL_PLAN.md#challenge-evaluation). The 17 packet targets address expected outcomes; their scores do not estimate real-world recall.
- [Changed files from the release baseline](https://github.com/rajaryan1111/vendorproof-ai/compare/94faff504b8ebac0ab06ffa355f4360a414300e1...codex/hackathon-transformation) · [Sector research and prioritized alternatives](HACKATHON_RESEARCH.md) · [Presenter guide and FAQ](HACKATHON.md).

### Remaining work

1. Collect consented redacted examples from two independent procurement teams, split by supplier/template, double-label uncertain fields, and measure reviewer time and missed discrepancies against manual review.
2. Evaluate unseen tables, multiline address spans, ambiguous local dates and low-density images. Add variation to sealed evaluation data before deciding whether to train a model.
3. Measure private worklist performance at realistic tenant sizes and run assistive-technology sessions with procurement reviewers. Browser widths and keyboard interactions cover only part of accessibility.
4. Keep hosted private intake unavailable while storage, scanning, isolation and reviewer identity cannot be guaranteed. Public sample verification and date arithmetic remain the hosted offering.
5. Government registration and beneficiary ownership require permitted independent sources. No such confirmation, commercial integration or pilot savings has been established.
