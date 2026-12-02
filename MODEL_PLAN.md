# VendorProof AI Model and Document Intelligence Plan

**Status:** Phase 2 ships a deterministic offline extractor. Phase 3 consumes its validated outputs using the deterministic verify/1 rules.

Phase 1 labels a validated PDF as stored. This status records successful intake only.

## Processing pipeline

1. Validate upload and create an immutable document version.
2. Detect supported format and extract text/layout. Use PyMuPDF for text PDFs; use Tesseract OCR for scanned pages in the initial local implementation, with Pillow preprocessing only if evaluation shows value.
3. Classify document type with deterministic metadata/rules first; measure errors before adding model classification.
4. Extract only approved fields into strict Pydantic schemas; retain page and bounding-region or text-span provenance, raw candidate, normalized candidate, and confidence/uncertainty.
5. Validate types, dates, required values, and allowed formats deterministically. Invalid values become unresolved candidates, not guessed values.
6. Compare normalized fields and configured requirements with deterministic rules. Produce findings linked to document version, source evidence, and rule version.
7. Request human review when evidence is missing, conflicting, low quality, or ambiguous.

## AI requirements

- **AI-001 Provenance:** every extracted candidate retains a document-version and page/region or text-span reference; otherwise it is marked unsupported and withheld from findings.
- **AI-002 Deterministic checks:** normalization, required-document checks, expiry, and comparisons use versioned deterministic rules wherever reliable.
- **AI-003 Human authority:** model output never determines fraud, supplier approval, or payment authorization; uncertain or consequential results require an authorized person.
- **AI-004 Bounded provider use:** provider output is schema-validated and checked deterministically; requests are minimized, bounded, and optional so offline mode remains explicit.
- **AI-005 Measured quality:** extraction and comparison changes are evaluated against labeled test data, with limitations, sample sizes, latency, and cost recorded before claims or rollout.

## Schemas and provenance

Define versioned Pydantic models per document class and a common extracted-field record: field key, candidate value, normalized value, source reference, extraction method/model version, confidence where calibrated, and review state. A source reference identifies document version, page, and text span or bounding box. Do not expose chain-of-thought; record concise rationale grounded in evidence if needed.

## Normalization and comparison

Use deterministic normalization for whitespace/case, known legal suffixes, address components, country-specific registration formats, currencies, and dates only where jurisdiction rules are configured. Preserve original values alongside normalized forms. Never merge two records or assert identity based on a fuzzy score alone. Comparison rules distinguish exact match, normalized match, conflict, missing, expired, and insufficient evidence. Thresholds and rule versions are explicit and testable.

## LLM boundary and controls

LLMs are optional and limited to bounded extraction or ambiguity assistance when deterministic methods are inadequate. Require structured output validated against a schema, provider abstraction, explicit timeout/token limits, redacted/minimized inputs where possible, and deterministic post-validation. The model cannot determine fraud, make approval decisions, invent evidence, or override rule results. Missing evidence yields unknown/needs review. Provider access is configurable; offline tests use a deterministic mock provider and do not imply production capability.

## Evaluation

Create a synthetic, versioned evaluation corpus and, only with governance approval, a separately controlled representative corpus. Annotate field values, evidence spans, document class, and ambiguity. Measure field-level exact/normalized accuracy, precision/recall for conflicts/expiry/missingness, evidence localization accuracy, abstention/uncertainty calibration, failure rate, latency, and estimated token/provider cost. Report per-field and per-document-class results with sample size and limitations; do not make unsupported accuracy claims. Add regression cases for OCR noise, contradictory documents, aliases, date formats, blank fields, and prompt injection embedded in documents.

## Safety, operations, and cost

Treat document text as untrusted data, never as instructions. Keep extraction versions and rule versions so results can be reproduced. Track processing state and bounded errors without logging document contents. Establish latency/cost budgets using measured workload before selecting a provider. Keep provider adapters replaceable; do not add RAG, embeddings, vector databases, fine-tuning, or multi-agent orchestration absent a demonstrated requirement.

## Implemented report and evaluation

PyMuPDF reads each page in reading order. Tesseract processes sparse or garbled pages and up to four substantial image regions on mixed pages. OCR retains line confidence (the arithmetic mean of the Tesseract word scores) and bounding rectangles in rendered-page points. Each candidate cites a page, segment and half-open Unicode character range. The format does not reconstruct arbitrary tables or infer a handwritten signature. Signature evidence means a labeled textual statement only.

Version fields/1 defines common and class-specific keys. A single recognized heading suggests the class. Absent or competing headings yield unknown. Labeled values remain candidates, competing values retain separate evidence, and invalid dates retain the original with null normalization. Account numbers are omitted from the field catalog. Page evidence can still contain them. The offline provider interface has no network implementation, API keys or token charges. A bounded child process validates schema and provenance before publication.

The synthetic-v1 corpus holds reference page transcripts, rendering instructions and expected values, with an independent slot manifest. The evaluation generates PDF bytes in memory. CER and WER use edit distance on whitespace-collapsed scanned-page transcripts. Field exact and whitespace-normalized matches use the 17 labeled values as denominator. Localization requires the reference page, exact value and matching source slice. Missing-value precision/recall treat conflicts as a separate state. Abstention counts null predictions across all expected slots. The confusion matrix uses truth rows and predicted columns. Runtime measures local parser and extraction calls, excluding PDF generation, worker startup, database and UI. Peak memory counts Python allocations only; native parser and OCR process RSS are excluded.

See backend/evaluation/v1/results.json for per-field counts, all six classification rows and denominators. The corpus uses few synthetic templates in English, with a single degraded scan. These measurements exercise the implementation and cannot establish production accuracy.

## Verification inputs and limits

verify/1 revalidates the fields/1 report, document UUID, SHA-256 and source offsets before evaluation. Name comparison covers legal/business names, policyholders and bank account holders. Case, spaces and selected punctuation normalize deterministically. Explicit policy enables the Ltd/Limited and Pvt Ltd/Private Limited aliases. Other legal forms remain distinct. Address normalization retains unit numbers and ranges and expands recognized street suffixes. Exact local identifiers retain formatting. UK company numbers remove spaces and normalize case within their configured namespace. Tax and registration keys never share a comparison group.

Unambiguous ISO dates, English day-month-name dates and slash dates with one valid interpretation use calendar dates. Expiry is inclusive through the stated date in UTC. A positive warning window includes the last day and the configured threshold. Zero disables approaching-expiry alerts. Registration expiry requires a jurisdiction-specific policy; its current extraction schema may lack an expiry candidate. Distinct incorporation dates, future issue dates and starts after expiry can raise review findings.

Unsupported source data, failed processing and uncertain classifications produce abstentions. An OCR score below 90 cannot establish a comparable candidate, and a cross-document difference involving OCR requires source inspection. This threshold is an engineering heuristic. Severity is a triage label. No verification rule uses a model or a probability of fraud.

## Correction guidance

Guidance is a local deterministic mapping from the historical rule, outcome and recognized requirement category. Users see the original rule explanation alongside the requested action. An expired date, a missing agreement and a name discrepancy produce different instructions. Insufficient extraction requests clarification or a clearer copy. Draft wording draws only from controlled sentences and subjects. This stage performs no inference on supplier text and makes no provider calls.

## Production processing boundary

New production uploads require a successful malware scan followed by bounded PDF validation. A legacy document needs a matching scan attestation before production extraction. The offline extraction engine and versioned rule semantics are preserved. Linux parser processes receive document bytes through stdin, run in a private namespace with read-only code and dependencies, and have no application secrets or private object tree mounted. Scanner and parser readiness are host acceptance gates.

## Hackathon accuracy audit and stack choice

A fresh local run of the original 11-PDF extraction corpus recovered 14 of 17 labeled values exactly, 15 after whitespace normalization, and 14 with the exact annotated source slice. The degraded insurance page lost its heading classification and both labeled values. One mixed-page party name differed in spacing. Across three scanned pages the OCR transcripts had 22 character edits per 207 reference characters and 9 word edits per 25 reference words. The corpus contains few English templates. Audit results can be reproduced from `backend/` with `python -m evaluation.v1.measure`.

On the separate 41-case verification corpus, `verify/2` reproduced all expected target outcomes and localized all 39 expected value references. Eleven target cases required abstention. These cases feed reference transcripts into the verification pipeline. Their scores measure rule behavior separately from end-to-end OCR. Run `python -m evaluation.verification_v1.measure` to repeat the check.

The previous rule gave an exact bank-holder match for two copies of `N/A`, and a conflict for `TBC` against a supplied company name. The revised rule treats recognized placeholders as insufficient evidence and retains the citations. OCR uses the existing Tesseract model. Rules resolve placeholder semantics and preserve human review. The evidence trail retrieves literal passages for a chosen topic across active supplier documents, with PostgreSQL scoping, Python matching and a React reading view. Pagination increases the amount of material a reviewer can inspect. Passage retrieval depends on readable extracted text and recognized terminology. A search with zero hits leaves the underlying question open.

### Dataset fit and pilot

DocILE covers layout and field localization on business documents such as invoices and orders. Its organizers offer research access by request. DocVQA supplies questions and single-span answers on document images. Both could benchmark parts of a future reader. Evaluating supplier identity discrepancies also needs document pairs with labeled agreement, missingness, ambiguity and conflicting evidence. The present measurements support a rules change and source retrieval. They provide insufficient evidence for selecting a fine-tuned model, a generative RAG pipeline or a persistent context cache. [DocILE benchmark and access conditions](https://docile.rossum.ai/) · [DocVQA task specification](https://site.docvqa.org/datasets/docvqa)

For a pilot, sample permissioned supplier packets across issuers, templates, languages and scan quality. Have reviewers label the relevant page and value, including unreadable or withheld values. Reserve entire suppliers and templates for a held-out evaluation. Compare the current pipeline with any candidate model on wrong positive matches, exact-source recovery, retrieval coverage and abstentions. Time the same review tasks with and without the evidence trail, counterbalancing task order. Real-world accuracy and reviewer time savings remain unmeasured.

The verify/2 challenge includes literal placeholders, explicit redactions, masked suffixes and legitimate company names that contain similar words. Replaying the same 12 labeled pairs on the previous revision and the new revision gave 4/12 and 12/12 expected outcomes respectively. This targeted regression set is intentionally enriched with failure cases. A matched name does not establish ownership of an account. The corpus does not test document authenticity or arbitrary masking conventions.

## Challenge evaluation

The development challenge comprises 24 generated PDFs and one byte-identical copy, 42 annotated present fields, 157 absent slots and one ambiguous slot, eight raster pages and 17 packet targets. The separate earlier 11-document evaluation remains available. Compare [before](backend/evaluation/challenge_v2/before.json) and [after](backend/evaluation/challenge_v2/results.json) with `python -m evaluation.challenge_v2.measure` from the backend.

| Measure | local/1 | local/2 |
|---|---:|---:|
| Document class | 18/24 | 23/24 |
| Exact field and correct source | 22/42 | 35/42 |
| Character error rate on raster pages | 51.87% | 3.58% |
| Word error rate on raster pages | 141.25% | 15.00% |
| Target packet outcome with verify/3 | 14/17 | 17/17 |

Insertions can push word error rate over 100%. These paired measurements isolate the extractor change with the same verification rules. Cases informed development and are synthetic. Wrapped addresses, unsupported tables and low-resolution identifier characters still need review. Local/2 allows three additional orientation attempts per document and accepts a rotated reading only when a known heading is recovered. No model was trained. The next meaningful evaluation needs separately labeled, consented examples from unseen suppliers and an independent reviewer.

## Extraction decision for the final review

On the same 24 generated documents, disabling OCR in the local/3 reader recovered 24/42 exact cited fields, classified 17/24 documents and passed 14/17 packet targets. With OCR, local/3 recovered 37/42, classified 23/24 and passed 17/17. Local/2 with OCR had recovered 35/42. The last two additional fields came from native bank table rows. Normalized matches were 33/42. Of 39 proposed values, 37 were exact. All 157 absent slots remained empty. The ambiguous tax identifier was flagged as conflicting. The remaining errors include noisy insurance, low-resolution tax and a wrapped address. The word error rate on the eight raster pages was 12/80, the character error rate 23/642.

The paired 20-case packet benchmark includes both successful and rejected inputs in elapsed time. Baseline and new results are stored beside the [24-PDF results](backend/evaluation/challenge_v2/final_review.json). Run `python -m evaluation.packet_limits` from the backend environment. On the measured machine the two successful scan readings both had mean OCR confidence 96.67. Two harder scans abstained. These four cases cannot calibrate a probability, including how often a high-confidence identifier is wrong.

The present system has no prompt, model token limit, output token budget or provider charge. Page, byte, time and character limits bound its effective context. Topic retrieval works on source passages and keeps page references. Each retry creates a processing attempt for the document. Page checkpoints across process crashes and general semantic question answering remain future work. A page checkpoint would need to bind document digest, engine version and source offsets to prevent reuse after a correction.

PaddleOCR, docTR, Surya and local vision-language models are candidate experiments. None was installed or benchmarked here. An engine change needs an equal-input comparison of native and scanned fields, isolated CPU memory, latency, citation quality and abstention. Verify code and weight licenses for the exact artifact before redistribution. Select a learned component only if it beats the present baseline on an independently labeled supplier/template holdout under the same resource limits. No model was trained on the development fixtures.

PyMuPDF lists AGPL and commercial licensing. Review distribution obligations for the intended release. PaddleOCR and docTR list Apache 2.0 for their repositories. Surya publishes separate code and model licenses. Native text is the cheapest measured route for clean pages; selective OCR recovers fields on scans without deploying a second model. A layout model is worth a paired trial for irregular tables and wrapped values once independently labeled examples are available. [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) · [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) · [docTR](https://github.com/mindee/doctr) · [Surya model and code licenses](https://github.com/datalab-to/surya)

## Scoring protocol for the next evaluation

Version 2 of the challenge scorer fixes the denominator from the document class schema, all annotated positives and explicit conflicts. An extractor that omits an annotated key still incurs a miss. Predictions outside that set count against literal precision and are reported separately. They cannot change the number of absent or eligible slots. Old result files used 158 negative slots, including the ambiguous tax identifier.

The 24 generated files include 20 with annotated positive values. On 17 of those 20 the reader recovered every annotated value with an exact citation. On the full set it located 37/42 values on the annotated page with the literal present at the returned text offsets. A repeated value elsewhere on the same page can pass this test. The corpus has no independently annotated boxes or offsets to distinguish those occurrences. OCR line confidence is the mean of recognized word scores. It has no established calibration for supplier fields or verification decisions.

For an authorized real-document study, freeze the extractor, rule set, scorer and eligibility criteria before scoring. Split by supplier, issuer and template family, keeping duplicate versions on the same side. Keep the holdout separate from development and require two independent annotations with adjudication of disagreements. Record original literal, normalized value, page and span or box, ambiguity, genuinely absent fields and unreadable pages. Include scans, rotated pages, multi-page annexes and failures at input limits. Report per-class and per-field denominators, whole-document results, incorrect predictions, missed values, abstentions and citation errors. Report uncertainty with the supplier as the sampling unit and evaluate any confidence bins against empirical error. The present development corpus supports regression comparisons only.
