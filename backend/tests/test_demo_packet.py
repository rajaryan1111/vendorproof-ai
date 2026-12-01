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
