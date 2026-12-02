"""Replay the bundled fictional PDFs. Run from backend: python -m evaluation.demo_packet."""

import hashlib
import json
from datetime import date
from pathlib import Path
from uuid import UUID

from app.intelligence.extract import build_report
from app.intelligence.pages import read_pages
from app.resolution.domain import guidance
from app.verification.engine import VERSION, Document, evaluate
from app.verification.passages import LABELS, passages
from app.verification.policy import Policy

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
PACKET = FRONTEND / "public/demo/packet"
SNAPSHOT = FRONTEND / "src/demoPacket.json"


def extract_packet(directory=PACKET):
    documents = {}
    for index, name in enumerate(
        ("registration", "original", "scan", "corrected", "pending"), 1
    ):
        data = (directory / f"{name}.pdf").read_bytes()
        key = UUID(int=index)
        digest = hashlib.sha256(data).hexdigest()
        report = build_report(key, digest, read_pages(data, "eng"))
        documents[name] = Document(str(key), digest, None, "needs_review", report)

    return documents


def run_packet(directory=PACKET):
    documents = extract_packet(directory)
    cases = []
    for name in ("original", "scan", "corrected", "pending"):
        pair = [documents["registration"], documents[name]]
        _, _, findings = evaluate(
            pair, Policy(jurisdiction=None, supplier_type=None), date(2026, 11, 24)
        )
        (finding,) = [row for row in findings if row["rule"] == "bank_holder"]
        citations = []
        for ref in finding["evidence"]:
            file, doc = next(
                (file, doc)
                for file, doc in documents.items()
                if doc.id == ref["document"]
            )
            text = doc.report.pages[ref["page"] - 1].segments[ref["segment"]].text
            start, end = ref["start"], ref["end"]
            if text[start:end] != ref["original"]:
                raise ValueError("Evidence does not match the source segment")
            citations.append(
                {
                    "file": file,
                    "sha256": doc.digest,
                    "page": ref["page"],
                    "method": ref["method"],
                    "before": text[:start].split("\n")[-1],
                    "value": ref["original"],
                    "after": text[end:].split("\n")[0],
                }
            )
        cases.append(
            {
                "id": name,
                "outcome": finding["outcome"],
                "explanation": finding["explanation"],
                "action": guidance(
                    "bank_holder", finding["outcome"], finding["explanation"]
                )["action"]
                if finding["requires_review"]
                else "Continue the remaining supplier checks.",
                "citations": citations,
            }
        )
    trails = {}
    for name, doc in documents.items():
        pages = [page.model_dump() for page in doc.report.pages]
        trails[name] = {
            topic: {
                "id": name,
                "filename": name + ".pdf",
                "pages": len(pages),
                **passages(pages, topic),
            }
            for topic in LABELS
        }
    fields = {}
    for name, doc in documents.items():
        extracted = []
        for candidate in doc.report.candidates:
            ref = candidate.source
            if ref is None or candidate.value is None:
                continue
            text = doc.report.pages[ref.page - 1].segments[ref.segment].text
            line_start = text.rfind("\n", 0, ref.start) + 1
            line_end = text.find("\n", ref.end)
            extracted.append(
                {
                    "label": candidate.key.replace("_", " ").capitalize(),
                    "value": candidate.value,
                    "page": ref.page,
                    "method": ref.method,
                    "line": text[line_start : line_end if line_end >= 0 else len(text)],
                }
            )
        fields[name] = extracted
    return {"version": VERSION, "cases": cases, "trails": trails, "fields": fields}


if __name__ == "__main__":
    print(json.dumps(run_packet(), indent=2))
