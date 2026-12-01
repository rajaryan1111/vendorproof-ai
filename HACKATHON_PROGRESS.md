# Final hackathon review

Baseline `d3a04c5ad3ecdfedff9f90e8966111b4e5162670`, clean tracked branch `codex/hackathon-transformation`. Follow-up branch `codex/final-hackathon-review`. The production smoke test independently exercised four signed-out comparisons and evidence downloads at 390–1440 px, the three-day coverage gap and three closed private endpoints. The same challenge scorer reproduced 35/42 exact values with citations on 24 synthetic documents.

## Initial judge assessment

| Category | Initial | Evidence |
|---|---:|---|
| Problem | 12/15 | Buyers publish actual document requirements. Customer time saved is unknown. |
| Innovation | 9/15 | Cited discrepancy and correction history are visible. Comparable products handle exceptions. |
| AI | 13/20 | Seven labeled values still missed on synthetic challenge. |
| Applicability | 9/15 | Private intake is operational on a suitable host. Hosted demo uses public fixtures. |
| Usability | 8/10 | Signed-out demo is accessible. Private saved drafts lack an outward handoff. |
| Reliability | 8/10 | Four complete workflows and recovery tests. Long packet boundaries scarcely exercised. |
| Security | 8/10 | Private routes fail closed; public concurrency cap leaves sequential requests unmetered. |
| Demo | 4/5 | Judge can inspect two actual source PDFs. No live pilot. |
| Total | **71/100** | Subjective engineering score, using the new eight-category rubric. |

## Priorities before implementation

| Priority | Evidence, cause and affected user | Fix, effort and acceptance |
|---|---|---|
| P1 | Private document validator and reader reject all PDFs over 40 pages, including lightweight searchable annexes. A supplier must split its evidence. | Extend native packet capacity within existing byte, character, subprocess and raster bounds. 1 day. Test first/last-page attribution, mixed scans and over-limit refusal. |
| P1 | Two ordinary labeled bank-table fields are absent in the challenge. Extraction demands a colon. | Support verified two-column native rows. Half day. Measure on the unchanged challenge and negative layouts. |
| P1 | The Render probe collapses all failures to false; operators cannot tell whether the namespace or parser failed. Public endpoints lack a request rate limit. | Record an allowlisted diagnosis and apply constant-space admission control. Half day. Test throttle/refill, unchanged health and private boundaries. |
| P2 | Approved clarification sentences are saved internally but reviewers manually transcribe them for the supplier. | Export a current authorized request with controlled page/field hints. Half day. Test roles, stale drafts and sensitive value exclusion. |
| P2 | A first-time judge starts on the insurance calculator, while the core supplier story lives on a second screen. | Give the case a clear entry point and explain the first decision. Validate in a signed-out browser. |
| P3 | No customer-labeled holdout or independent registry integration. | Conduct a consented pilot. Do not train or infer fraud from these fixtures. |

## Final judge reassessment

| Category | Before → after | What changed the score |
|---|---|---|
| Problem understanding | 12 → 12 / 15 | Buyer forms substantiate the workflow. No buyer measured the return rate. |
| Innovation | 9 → 10 / 15 | A recipient can now act on a field/page request without seeing the reviewer's private evidence. Comparable systems support clarification. |
| AI and technical depth | 13 → 14 / 20 | Two additional literal fields recovered with exact sources. An incomplete OCR attempt can no longer support a positive verification. |
| Applicability | 9 → 10 / 15 | A lightweight 80-page annex passes private intake and retains its final-page source. Hosted private intake would require a suitable environment. |
| Usability | 8 → 9 / 10 | A prominent public case entry and one-click private handoff address two observed workflow gaps. Supplier usability still needs observation. |
| Reliability | 8 → 9 / 10 | Paired 20-case limit benchmark, a private upload-to-worker regression, explicit partial failure handling and a browser download regression. |
| Security | 8 → 8 / 10 | Added shared rate budget, controlled probe logs and handoff checks. No independent penetration assessment or tenant load isolation. |
| Demonstration | 4 → 4 / 5 | Reviewers can show original, scan, correction and missing evidence live. The public inputs remain fictional. |
| **Total** | **71 → 76 / 100** | Engineering judgment on observable behavior. No competition result or third-party endorsement is implied. |

## Results and cost

| Measured on this machine | Baseline | Final |
|---|---:|---:|
| Exact fields with correct citation on the fixed 24 PDFs | 35/42 | 37/42 |
| Packet rule targets on the same corpus | 17/17 | 17/17 |
| New boundary cases with expected outcome and page | 9/20 | 18/20 |
| Boundary suite median / slowest case, milliseconds | 2.74 / 432.68 | 20.16 / 428.23 |
| Benchmark runner peak resident memory, MiB | 98.50 | 100.73 |

The old reader rejected long documents early. Its median therefore includes less work. Two 80-page searchable documents took 39.70 and 41.72 ms in the final benchmark. These are local extraction measurements excluding upload, network, scan admission and queue time. Peak resident memory covers the runner process, excluding separate OCR processes. Frontend build assets measured 119.20 kB gzip for the main application and 1.03 kB gzip for the coverage script. The public service uses no database, worker or paid model calls. Incremental provider charge for these changes is ₹0 under the existing personal validation scope. Local electricity and reviewer labor were not measured. The private database pool permits four connections plus two overflow per process. Throughput under real multi-tenant load and venue cold-start latency need measurement.

## What to disclose and what would change the conclusion

| Limitation to disclose to judges | Effect | Evidence or prerequisite for a fix |
|---|---|---|
| All measured packets are fictional; English vocabulary and a few layouts dominate. | Unknown accuracy and time savings on diverse suppliers. | With consent, label an unseen supplier/template holdout and time counterbalanced manual/assisted reviews. |
| Low-resolution and noisy scans, wrapped addresses and irregular tables can fail. | A reviewer may need a clearer scan or a corrected field. | Add independently labeled page regions. Compare layout-aware readers on the same evidence and compute budget. |
| Public demo accepts fixed exhibits and date inputs. | A judge cannot submit a private packet on the free public service. | Demonstrate private intake on the prepared local instance. Secure isolation, scanner and durable private services are prerequisites for hosted private intake. |
| A process crash retries the document, with no persisted page checkpoints. | Large jobs repeat work. A file above 5 MiB, 80 pages or 40 raster pages needs splitting. | A checkpoint design must bind the file digest, page and engine version and pass crash/retry tests. |
| Document agreement cannot establish identity, ownership or absence of fraud. | Payment approval needs independent controls. | An authorized registry/bank route and human decision are necessary. |
| Tenant-level volume, retention erasure and supplier receipt are operational responsibilities. | A public burst can temporarily exhaust shared quota. Exported text or backups can outlive a case. | Monitor usage, rehearse retention and agree a secure external channel with a pilot buyer. |
| No external judge, commercial buyer pilot or independently audited security assurance. | Score, ROI and market advantage remain uncertain. | Record observed behavior and measure decision quality with actual reviewers. |

Use the [four-minute rehearsal, questions and offline fallback](HACKATHON.md), [research and ranked opportunities](HACKATHON_RESEARCH.md), [architecture](ARCHITECTURE.md) and [paired model evaluation](MODEL_PLAN.md). Review the [release checks](https://github.com/rajaryan1111/vendorproof-ai/actions/workflows/quality.yml?query=branch%3Acodex%2Ffinal-hackathon-review) for the pushed revision.
