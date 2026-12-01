from uuid import UUID

from sqlalchemy import text

from app.intelligence.worker import run_one
from app.verification.passages import passages
from evaluation.v1.fixtures import make_pdf


def test_passage_coordinates_and_limits():
    lines = [
        "An unrelated beneficiaryship statement.",
        "Ω🌿 " + "α" * 60 + " ACCOUNT HOLDER NAME: Faux Works " + "β" * 140,
        "Payee: Example\nBeneficiary: Second\nBank name: Third\nPayee: Fourth",
    ]
    pages = [
        {"number": 1, "segments": [{"method": "native", "text": lines[0]}]},
        {
            "number": 2,
            "segments": [{"method": "ocr", "text": line} for line in lines[1:]],
        },
    ]
    found = passages(pages, "bank")
    assert found["matches"] == 5
    assert len(found["passages"]) == 4
    first = found["passages"][0]
    assert (first["page"], first["segment"], first["method"]) == (2, 0, "ocr")
    assert first["match"] == "ACCOUNT HOLDER NAME" and first["clipped"]
    assert len(first["before"]) == 48 and len(first["after"]) == 96
    for hit in found["passages"]:
        source = pages[hit["page"] - 1]["segments"][hit["segment"]]["text"]
        start, end = hit["start"], hit["end"]
        assert source[start:end] == hit["match"]
        assert source[:start].endswith(hit["before"])
        assert source[end:].startswith(hit["after"])
    assert passages(pages, "validity") == {"matches": 0, "passages": []}


def test_evidence_trail_inventory_access_and_provenance(accounts):
    admin = accounts["admin"]
    path = "/api/v1/suppliers"
    sid = admin.post(path, json={"name": "Sample inquiry"}).json()["id"]
    base = f"{path}/{sid}"
    endpoint = base + "/verification/evidence-trail"
    bank = {"topic": "bank"}
    assert admin.get(endpoint, params=bank).json() == {"documents": [], "next": None}
    for role in ("reviewer", "operator", "auditor"):
        assert accounts[role].get(endpoint, params=bank).status_code == 403
    assert accounts["outside"].get(endpoint, params=bank).status_code == 404
    assert admin.get(endpoint, params={"topic": "invalid"}).status_code == 422
    ids = []
    for i in range(6):
        doc = make_pdf(
            {
                "pages": [
                    "Bank verification letter",
                    f"Account holder: Sample {i} Ltd\nBeneficiary: 1234567890123456",
                ],
                "media": ["native", "native"],
            }
        )
        response = admin.post(
            base + "/documents",
            headers={
                "Content-Type": "application/pdf",
                "X-Filename": f"sample-{i}.pdf",
            },
            content=doc,
        )
        assert response.status_code == 201
        ids.append(response.json()["id"])
    first = admin.get(endpoint, params=bank)
    assert first.status_code == 200 and "no-store" in first.headers["Cache-Control"]
    batch = first.json()
    assert [row["id"] for row in batch["documents"]] == sorted(ids)[:5]
    assert batch["next"] == sorted(ids)[4]
    rest = admin.get(endpoint, params={**bank, "after": batch["next"]}).json()
    assert (
        rest["next"] is None
        and [row["id"] for row in rest["documents"]] == sorted(ids)[5:]
    )
    assert all(
        row["pages"] == 0 and row["passages"] == [] for row in batch["documents"]
    )

    key = min(ids)
    docpath = f"{base}/documents/{key}"
    processing = docpath + "/processing"
    job = admin.get(processing).json()[0]["id"]
    assert run_one(admin.app.state.engine, admin.app.state.settings, UUID(job))
    private_result = admin.get(endpoint, params=bank)
    assert "12345678" not in private_result.text
    result = private_result.json()["documents"][0]
    assert (result["attempt"], result["pages"], result["matches"]) == (job, 2, 2)
    assert result["passages"][0]["page"] == 2
    assert result["passages"][0]["after"].strip() == f": Sample {ids.index(key)} Ltd"

    # A valid older attempt must not supply excerpts for a newer queued attempt.
    new = admin.post(processing, params={"after": job}).json()["id"]
    result = admin.get(endpoint, params=bank).json()["documents"][0]
    assert (result["attempt"], result["pages"], result["passages"]) == (new, 0, [])
    assert run_one(admin.app.state.engine, admin.app.state.settings, UUID(new))
    with admin.app.state.engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE processing_attempts SET report=jsonb_set(report,'{version_digest}',to_jsonb(CAST(:digest AS text))) WHERE id=:job"
            ),
            {"digest": "0" * 64, "job": new},
        )
    assert admin.get(endpoint, params=bank).json()["documents"][0]["passages"] == []
    assert admin.delete(docpath).is_success
    result = admin.get(endpoint, params=bank).json()
    assert {row["id"] for row in result["documents"]} == set(ids) - {key}
    assert result["next"] is None
    assert admin.delete(base).is_success
    assert admin.get(endpoint, params=bank).status_code == 404


def test_ocr_neighbor_is_bounded_and_never_crosses_a_page():
    long = "Fictional supplier " * 15
    pages = [
        {
            "number": 1,
            "segments": [
                {"method": "ocr", "text": "Beneficiary:"},
                {"method": "ocr", "text": long},
                {"method": "ocr", "text": "Payee: Supplied inline"},
                {"method": "ocr", "text": "Unrelated text"},
                {"method": "ocr", "text": "Account holder:"},
            ],
        },
        {
            "number": 2,
            "segments": [
                {"method": "ocr", "text": "Different page"},
                {"method": "native", "text": "Bank name:"},
                {"method": "ocr", "text": "Image text"},
            ],
        },
    ]
    hits = passages(pages, "bank")["passages"]
    assert hits[0]["next_line"]["segment"] == 1
    assert hits[0]["next_line"]["text"] == long[:96]
    assert [hit["next_line"] for hit in hits[1:]] == [None, None, None]


def test_passages_conceal_sensitive_values_even_at_excerpt_boundaries():
    for source in [
        "Payee:" + " " * 89 + "1234567890123456",
        "GB29 NWBK 6016 1331 9268 19 Payee: sample",
    ]:
        (hit,) = passages(
            [{"number": 1, "segments": [{"method": "native", "text": source}]}], "bank"
        )["passages"]
        context = hit["before"] + hit["after"]
        assert "123456" not in context and "NWBK" not in context
