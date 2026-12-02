"""From backend: python -m evaluation.challenge_v2.measure"""

import hashlib
import json
import platform
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path
from statistics import median
from time import perf_counter
from types import SimpleNamespace
from uuid import UUID

import pymupdf
from pydantic import ValidationError

from app.intelligence.extract import build_report
from app.intelligence.pages import ProcessingError, read_pages
from app.intelligence.schema import ENGINE
from app.verification.engine import VERSION, Document, evaluate
from app.verification.policy import Policy
from evaluation.v1.measure import distance, rate

from .corpus import CONFLICTS, DOCUMENTS, DUPLICATES, PACKETS
from .fixtures import make_pdf

ALERTS = {"conflict", "duplicate", "expired", "missing_document", "approaching"}
SLOTS = json.loads((Path(__file__).parents[1] / "v1" / "slots.json").read_text())


def duration(samples):
    return {
        "median_ms": round(median(samples) * 1000, 2),
        "max_ms": round(max(samples) * 1000, 2),
    }


def score_fields(name, category, fields, candidates, report):
    counts = Counter()
    expected_fields = (
        set(SLOTS[category])
        | set(fields)
        | {field for doc, field in CONFLICTS if doc == name}
    )
    for field in expected_fields | set(candidates):
        annotation = fields.get(field)
        cand = candidates.get(field)
        has_value = bool(cand and cand.value is not None)
        counts["predictions"] += has_value
        if field not in expected_fields:
            counts["outside_schema_predictions"] += has_value
            continue
        counts.update(slots=1, abstentions=not has_value)
        if annotation is None:
            if (name, field) in CONFLICTS:
                counts["conflict_slots"] += 1
                counts["conflict_single_predictions"] += has_value
                counts["correct_conflicts"] += bool(
                    cand
                    and cand.status == "conflicting"
                    and {(r.page, r.original) for r in cand.alternatives}
                    == CONFLICTS[name, field]
                )
            else:
                counts["negative_slots"] += 1
                counts["spurious"] += has_value
            continue
        page, literal, *normalized = annotation
        counts["positive_slots"] += 1
        exact = bool(has_value and cand.value == literal)
        counts["exact"] += exact
        expected_norm = normalized[0] if normalized else literal
        counts["normalized"] += bool(
            has_value
            and cand.normalized == expected_norm
            and (expected_norm is not None or exact)
        )
        ref = cand.source if cand else None
        counts["localized"] += bool(
            exact
            and ref
            and ref.page == page
            and report.pages[page - 1].segments[ref.segment].text[ref.start : ref.end]
            == literal
        )
    return counts


def score():
    totals = Counter()
    docs, reports, errors, per_document = {}, {}, {}, {}
    processing_time, verify_time = [], []
    for i, (name, (category, pages, fields)) in enumerate(DOCUMENTS.items(), 1):
        pdf = make_pdf(pages)
        digest = hashlib.sha256(pdf).hexdigest()
        key = UUID(int=i)
        started = perf_counter()
        try:
            report = build_report(key, digest, read_pages(pdf, "eng"))
        except (ProcessingError, ValidationError) as exc:
            errors[name] = type(exc).__name__
            report = None
        processing_time.append(perf_counter() - started)
        payload = report.model_dump(mode="json") if report else None
        reports[name] = payload
        docs[name] = Document.load(
            SimpleNamespace(
                id=key,
                digest=digest,
                attempt=key,
                state="needs_review" if report else "failed",
                report=payload,
            )
        )
        totals["classification_correct"] += bool(
            report and report.classification.category == category
        )
        counts = Counter()
        for n, (medium, transcript) in enumerate(pages, 1):
            if medium in {"blank", "native"}:
                continue
            expected = " ".join(transcript.split())
            observed = (
                " ".join(" ".join(s.text for s in report.pages[n - 1].segments).split())
                if report
                else ""
            )
            counts.update(
                ocr_pages=1,
                char_errors=distance(expected, observed),
                reference_chars=len(expected),
                word_errors=distance(expected.split(), observed.split()),
                reference_words=len(expected.split()),
            )
        candidates = {c.key: c for c in report.candidates} if report else {}
        counts.update(score_fields(name, category, fields, candidates, report))
        totals.update(counts)
        per_document[name] = {
            "category": report.classification.category if report else None,
            "expected_category": category,
            "exact": counts["exact"],
            "exact_with_citation": counts["localized"],
            "annotated_values": counts["positive_slots"],
        }
        if counts["ocr_pages"]:
            per_document[name].update(
                char_edits=counts["char_errors"], word_edits=counts["word_errors"]
            )
    for i, (alias, base) in enumerate(DUPLICATES.items(), 1 + len(DOCUMENTS)):
        # Reuse the serialized bytes' digest, updating the second inventory identity and attempt.
        key = UUID(int=i)
        payload = {**reports[base], "document_id": str(key)} if reports[base] else None
        docs[alias] = Document.load(
            SimpleNamespace(
                id=key,
                digest=docs[base].digest,
                attempt=key,
                state=docs[base].state,
                report=payload,
            )
        )
    v = Counter()
    misses = []
    for packet, rule, expected, rules in PACKETS:
        policy = Policy.model_validate({"legal_suffix_aliases": True, "rules": rules})
        started = perf_counter()
        _, _, results = evaluate([docs[k] for k in packet], policy, date(2026, 12, 1))
        verify_time.append(perf_counter() - started)
        outcomes = [row["outcome"] for row in results if row["rule"] == rule]
        if outcomes != [expected]:
            misses.append(
                {
                    "documents": packet,
                    "rule": rule,
                    "expected": expected,
                    "observed": outcomes,
                }
            )
        predicted = any(outcome in ALERTS for outcome in outcomes)
        wanted = expected in ALERTS
        v[
            "tp"
            if wanted and predicted
            else "fn"
            if wanted
            else "fp"
            if predicted
            else "tn"
        ] += 1
    return {
        "dataset": "synthetic-challenge-v2",
        "scoring_version": 3,
        "distinct_pdfs": len(DOCUMENTS),
        "duplicate_copies": len(DUPLICATES),
        "extractor": ENGINE,
        "verifier": VERSION,
        "platform": platform.system() + " " + platform.machine(),
        "python": platform.python_version(),
        "pymupdf": pymupdf.VersionBind,
        "ocr": subprocess.check_output(
            ["tesseract", "--version"], text=True
        ).splitlines()[0],
        "processing_failures": errors,
        "counts": dict(totals),
        "classification_accuracy": rate(
            totals["classification_correct"], len(DOCUMENTS)
        ),
        "CER": rate(totals["char_errors"], totals["reference_chars"]),
        "WER": rate(totals["word_errors"], totals["reference_words"]),
        "field_exact": rate(totals["exact"], totals["positive_slots"]),
        "field_normalized": rate(totals["normalized"], totals["positive_slots"]),
        "literal_precision": rate(totals["exact"], totals["predictions"]),
        "literal_recall": rate(totals["exact"], totals["positive_slots"]),
        "absent_slot_false_positive_rate": rate(
            totals["spurious"], totals["negative_slots"]
        ),
        "literal_false_negative_rate": rate(
            totals["positive_slots"] - totals["exact"], totals["positive_slots"]
        ),
        "evidence_localization": rate(totals["localized"], totals["positive_slots"]),
        "slot_abstention": rate(totals["abstentions"], totals["slots"]),
        "extraction_latency": duration(processing_time),
        "per_document": per_document,
        "packet_verification": {
            "targets": len(PACKETS),
            "correct_outcomes": len(PACKETS) - len(misses),
            "misses": misses,
            "alert_confusion": dict(v),
            "precision": rate(v["tp"], v["tp"] + v["fp"]),
            "recall": rate(v["tp"], v["tp"] + v["fn"]),
            "false_positive_rate": rate(v["fp"], v["fp"] + v["tn"]),
            "false_negative_rate": rate(v["fn"], v["fn"] + v["tp"]),
            "verification_latency": duration(verify_time),
        },
    }


if __name__ == "__main__":
    print(json.dumps(score(), indent=2))
