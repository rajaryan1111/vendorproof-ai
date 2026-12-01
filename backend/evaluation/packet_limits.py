"""Paired synthetic packet benchmark. See MODEL_PLAN.md for the baseline command."""

import hashlib
import json
import platform
import resource
import sys
from statistics import median
from time import perf_counter
from uuid import UUID

from app.intelligence.extract import build_report
from app.intelligence.pages import ProcessingError, read_pages
from app.intelligence.schema import ENGINE
from evaluation.challenge_v2.fixtures import make_pdf


# Each packet asks one independently authored question. The last native page may
# contain the only answer. Missing or conflicting answers must stay empty.
def packets():
    for count in (1, 8, 40, 41, 64, 80):
        for layout in ("prose", "table"):
            value = f"DEMO-{count:03d}"
            last = (
                "Registration number: " + value
                if layout == "prose"
                else "Item             Value\nRegistration number       " + value
            )
            pages = [
                ("native", "Metal fabrication terms and inspection schedule")
            ] * count
            pages[0] = (
                "native",
                "Company registration certificate\nLegal name: Synthetic Foundry",
            )
            pages[-1] = ("native", pages[-1][1] + "\n" + last)
            yield f"{layout}-{count}", pages, "registration_number", value, count
    for medium in ("scan", "scan90", "low", "noisy"):
        yield (
            medium,
            [(medium, "Bank verification letter\nAccount holder: Fictional Quarry")],
            "account_holder",
            "Fictional Quarry",
            1,
        )
    yield (
        "absent",
        [("native", "Supplier agreement\nContract for textiles")],
        "parties",
        None,
        None,
    )
    yield (
        "disputed",
        [
            ("native", "Supplier agreement\nParties: Example A"),
            ("native", "Parties: Example B"),
        ],
        "parties",
        None,
        None,
    )
    yield (
        "missing-page",
        [("native", "Insurance certificate"), ("blank", "")],
        "policy_number",
        None,
        None,
    )
    yield (
        "columns-no-header",
        [("native", "Bank verification letter\nBank name       Wrong column")],
        "bank_name",
        None,
        None,
    )


def run():
    rows, times = [], []
    for name, pages, field, expected, n in packets():
        pdf = make_pdf(pages)
        start = perf_counter()
        actual = source = confidence = error = None
        try:
            result = build_report(
                UUID(int=1), hashlib.sha256(pdf).hexdigest(), read_pages(pdf, "eng")
            )
            c = (
                next(c for c in result.candidates if c.key == field)
                if result.candidates
                else None
            )
            if c and c.source:
                seg = result.pages[c.source.page - 1].segments[c.source.segment]
                actual, source = seg.text[c.source.start : c.source.end], c.source.page
                confidence = seg.confidence
        except ProcessingError as exc:
            error = str(exc)
        ms = round((perf_counter() - start) * 1000, 2)
        times.append(ms)
        rows.append(
            {
                "case": name,
                "pages": len(pages),
                "bytes": len(pdf),
                "expected": expected,
                "predicted": actual,
                "expected_page": n,
                "page": source,
                "ocr_line_confidence": confidence,
                "correct": not error and (actual, source) == (expected, n),
                "ms": ms,
                "error": error,
            }
        )
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "engine": ENGINE,
        "system": platform.platform(),
        "cases": len(rows),
        "correct": sum(r["correct"] for r in rows),
        "median_ms": median(times),
        "max_ms": max(times),
        "process_peak_mib": round(
            rss / (1024**2 if sys.platform == "darwin" else 1024), 2
        ),
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
