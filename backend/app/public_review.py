"""Run the normal verifier on the five published fictional PDF transcripts."""

import json
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import TypeAdapter

from .intelligence.extract import build_report
from .intelligence.schema import Page
from .verification.engine import VERSION, Document, evaluate
from .verification.policy import Policy

router = APIRouter()
CASES = ("original", "scan", "corrected", "pending")


@cache
def packet():
    return json.loads(Path(__file__).with_name("demo_pages.json").read_text())


def sample_document(name):
    row = packet()[name]
    pages = TypeAdapter(list[Page]).validate_json(json.dumps(row["pages"]))
    report = build_report(UUID(row["id"]), row["digest"], pages)
    return Document(row["id"], row["digest"], None, "needs_review", report)


@router.get("/api/v1/public/review/{edition}")
def compare_edition(edition: str):
    headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    if edition not in CASES:
        return JSONResponse(
            {"error": "unknown_edition"}, status_code=404, headers=headers
        )
    pair = [sample_document("registration"), sample_document(edition)]
    _, _, findings = evaluate(
        pair, Policy(jurisdiction=None, supplier_type=None), datetime.now(UTC).date()
    )
    (finding,) = [f for f in findings if f["rule"] == "bank_holder"]
    return JSONResponse(
        {
            "version": VERSION,
            "edition": edition,
            "outcome": finding["outcome"],
            "explanation": finding["explanation"],
            "citations": [
                {"digest": ref["digest"], "page": ref["page"], "value": ref["original"]}
                for ref in finding["evidence"]
            ],
        },
        headers=headers,
    )
