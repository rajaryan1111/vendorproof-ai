import json
import subprocess

from evaluation.demo_packet import FRONTEND, SNAPSHOT, run_packet


def test_published_cases_match_pdf_bytes_and_engine(tmp_path):
    subprocess.run(["node", FRONTEND / "scripts/demo-pdfs.mjs", tmp_path], check=True)
    packet = run_packet(tmp_path)
    assert packet == json.loads(SNAPSHOT.read_text())
    assert [row["outcome"] for row in packet["cases"]] == [
        "conflict",
        "insufficient",
        "exact_match",
        "insufficient",
    ]
    for case in packet["cases"]:
        assert len(case["citations"]) == 2
        for ref in case["citations"]:
            assert ref["value"] in {
                "Orchid Metal Works Ltd",
                "Orchid Metal Trading Ltd",
                "TBC",
            }
            assert ref["page"] == 1
        assert case["citations"][1]["method"] == (
            "ocr" if case["id"] == "scan" else "native"
        )


def test_public_backend_runs_the_verifier_against_published_sources():
    from fastapi.testclient import TestClient

    from app.platform_check import app

    packet = json.loads(SNAPSHOT.read_text())
    client = TestClient(app)
    for case in packet["cases"]:
        response = client.get("/api/v1/public/review/" + case["id"])
        assert response.headers["Cache-Control"] == "no-store"
        body = response.json()
        assert (
            body["version"],
            body["edition"],
            body["outcome"],
            body["explanation"],
        ) == (packet["version"], case["id"], case["outcome"], case["explanation"])
        assert body["citations"] == [
            {"digest": r["sha256"], "page": r["page"], "value": r["value"]}
            for r in case["citations"]
        ]
    assert client.get("/api/v1/public/review/anything").status_code == 404
    assert client.post("/api/v1/public/review/original").status_code == 503


def test_walkthrough_fields_are_cited_and_belong_to_the_published_samples():
    packet = json.loads(SNAPSHOT.read_text())
    assert set(packet["fields"]) == {
        "registration",
        "original",
        "scan",
        "corrected",
        "pending",
    }
    for sample, fields in packet["fields"].items():
        assert len(fields) >= 2
        for field in fields:
            assert field["value"] in field["line"]
            assert field["page"] == 1
            assert field["method"] == ("ocr" if sample == "scan" else "native")
