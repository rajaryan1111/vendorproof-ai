from hashlib import sha256
from subprocess import CompletedProcess
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.intelligence.extract import build_report
from app.intelligence.pages import ProcessingError, read_pages
from app.platform_check import probe_outcome
from app.public_coverage import router as coverage
from app.public_limits import PublicBudget
from app.public_review import router as reviews
from evaluation.challenge_v2.fixtures import make_pdf


def test_public_budget_is_shared_and_refills_without_trusting_headers():
    clock = [0.0]
    depends = [Depends(PublicBudget(2, 1, lambda: clock[0]))]
    api = FastAPI()
    api.include_router(coverage, dependencies=depends)
    api.include_router(reviews, dependencies=depends)
    client = TestClient(api)
    assert client.get("/api/v1/public/review/original").status_code == 200
    assert client.get("/api/v1/public/coverage").status_code == 422
    url = "/api/v1/public/review/corrected"
    busy = client.get(url, headers={"X-Forwarded-For": "example"})
    assert busy.status_code == 429 and busy.headers["retry-after"] == "1"
    clock[0] += 1
    assert client.get(url).status_code == 200


@pytest.mark.parametrize(
    ("code", "stdout", "stderr", "expected"),
    [
        (0, b"parser-ready", b"", "ready"),
        (
            1,
            b"",
            b"bwrap: Creating new namespace failed: Operation not permitted",
            "namespace_denied",
        ),
        (1, b"parser-ready", b"internal text", "probe_failed"),
    ],
)
def test_probe_returns_only_controlled_outcome(code, stdout, stderr, expected):
    assert probe_outcome(CompletedProcess([], code, stdout, stderr)) == expected


def test_long_packet_retains_last_page_source_and_conflicts():
    pages = [("native", "Company registration certificate\nLegal name: Paper Mill")]
    pages += [("native", "Schedule of contract terms")] * 78
    pages += [
        (
            "native",
            "Item              Value\nRegistration number      DEMO-P80\nLegal name      Another Mill",
        )
    ]
    pdf = make_pdf(pages)
    report = build_report(uuid4(), sha256(pdf).hexdigest(), read_pages(pdf, "eng"))
    candidates = {c.key: c for c in report.candidates}
    assert candidates["registration_number"].source.page == 80
    assert [r.page for r in candidates["legal_name"].alternatives] == [1, 80]
    with pytest.raises(ProcessingError, match="unsupported_pdf"):
        read_pages(make_pdf(pages + [("blank", "")]), "eng")


def test_raster_page_budget_is_independent_of_native_page_limit(monkeypatch):
    import app.intelligence.pages as reader

    monkeypatch.setattr(reader, "ocr", lambda *args, **kwargs: [])
    with pytest.raises(ProcessingError, match="ocr_page_limit"):
        read_pages(make_pdf([("scan", "Company registration certificate")] * 41), "eng")


@pytest.mark.parametrize(
    "text",
    [
        "Account holder          Incorrect",
        "Item     Value\nAccount holder    Name  Extra",
        "Item     Value\n\nAccount holder    Incorrect",
    ],
)
def test_unstructured_columns_do_not_become_evidence(text):
    pdf = make_pdf([("native", "Bank verification letter\n" + text)])
    report = build_report(uuid4(), sha256(pdf).hexdigest(), read_pages(pdf, "eng"))
    assert next(c for c in report.candidates if c.key == "account_holder").value is None


def test_one_ocr_timeout_preserves_later_native_source_but_abstains(monkeypatch):
    from datetime import date

    import app.intelligence.pages as reader
    from app.verification.engine import Document, evaluate
    from app.verification.policy import Policy

    def timeout(*args, **kwargs):
        raise ProcessingError("ocr_timeout")

    monkeypatch.setattr(reader, "ocr", timeout)
    pdf = make_pdf(
        [
            ("scan", "Tax certificate"),
            ("native", "Bank verification letter\nAccount holder: Test Paper Mill"),
        ]
    )
    pages = read_pages(pdf, "eng")
    key, digest = uuid4(), sha256(pdf).hexdigest()
    report = build_report(key, digest, pages)
    assert report.pages[0].warning == "ocr_timeout"
    assert (
        next(c for c in report.candidates if c.key == "account_holder").source.page == 2
    )
    inventory, _, findings = evaluate(
        [Document(str(key), digest, None, "needs_review", report)],
        Policy(),
        date(2026, 12, 1),
    )
    assert inventory[0]["category"] == "unknown"
    issue = next(f for f in findings if f["rule"] == "page_quality")
    assert issue["evidence"][0]["page"] == 1 and issue["requires_review"]
