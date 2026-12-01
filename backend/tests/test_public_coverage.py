import pytest
from fastapi.testclient import TestClient

from app.platform_check import app

URL = "/api/v1/public/coverage"
DATES = {
    "policy_start": "2026-05-04",
    "policy_end": "2026-05-10",
    "work_start": "2026-05-04",
    "work_end": "2026-05-10",
}


@pytest.mark.parametrize(
    ("start", "end", "missing", "first"),
    [
        ("2026-05-04", "2026-05-10", 0, None),
        ("2026-05-10", "2026-05-10", 0, None),
        ("2026-05-03", "2026-05-11", 2, "2026-05-03"),
        ("2026-05-07", "2026-05-12", 2, "2026-05-11"),
        ("2026-05-01", "2026-05-02", 2, "2026-05-01"),
        ("2026-05-12", "2026-05-14", 3, "2026-05-12"),
    ],
)
def test_public_work_period(start, end, missing, first):
    response = TestClient(app).get(
        URL, params={**DATES, "work_start": start, "work_end": end}
    )
    assert (
        response.status_code == 200 and response.headers["cache-control"] == "no-store"
    )
    assert response.json()["gap_days"] == missing
    assert response.json()["first_gap"] == first
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    "bad",
    [
        {"work_end": "2026-05-01"},
        {"policy_start": "2026-05-11"},
        {"policy_end": "2026-02-30"},
        {"name": "sensitive-example"},
        {"work_end": "20260510"},
        {"policy_end": ""},
    ],
)
def test_bad_dates_are_rejected_without_echo(bad):
    response = TestClient(app).get(URL, params={**DATES, **bad})
    assert response.status_code == 422 and "sensitive-example" not in response.text


def test_native_form_and_private_boundary():
    client = TestClient(app)
    response = client.get(URL, params=DATES, headers={"Accept": "text/html"})
    assert response.status_code == 200 and "Work dates fit" in response.text
    assert client.post(URL, json=DATES).status_code == 503
    assert client.get("/api/v1/account").status_code == 503
