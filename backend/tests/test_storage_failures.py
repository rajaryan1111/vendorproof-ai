import os
from uuid import uuid4

import pytest

from app.documents import PrivateFiles
from evaluation.v1.fixtures import make_pdf


def test_failed_sync_cleans_only_the_new_object(tmp_path, monkeypatch):
    files = PrivateFiles(tmp_path)
    tenant, original, interrupted = uuid4(), uuid4(), uuid4()
    files.put(tenant, original, b"existing")
    with pytest.raises(FileExistsError):
        files.put(tenant, original, b"replacement")

    def disk_unavailable(_fd):
        raise OSError("simulated local disk failure")

    monkeypatch.setattr(os, "fsync", disk_unavailable)
    with pytest.raises(OSError):
        files.put(tenant, interrupted, b"partial")
    assert not files.path(tenant, interrupted).exists()
    assert files.path(tenant, original).read_bytes() == b"existing"


def test_missing_stored_object_returns_controlled_conflict(accounts):
    admin = accounts["admin"]
    tenant = admin.get("/api/v1/account").json()["tenant"]
    sid = admin.post("/api/v1/suppliers", json={"name": "Storage check"}).json()["id"]
    docs = f"/api/v1/suppliers/{sid}/documents"
    pdf = make_pdf({"pages": ["Bank verification letter"], "media": ["native"]})
    key = admin.post(
        docs,
        content=pdf,
        headers={"Content-Type": "application/pdf", "X-Filename": "source.pdf"},
    ).json()["id"]
    (admin.app.state.settings.storage_root / tenant / key).unlink()
    response = admin.get(f"{docs}/{key}")
    assert response.status_code == 409 and response.json() == {
        "error": {"code": "http_409"}
    }
    assert not response.headers.get("Content-Disposition")


def test_write_failure_rolls_back_replacement_and_queued_attempt(accounts, monkeypatch):
    admin = accounts["admin"]
    sid = admin.post("/api/v1/suppliers", json={"name": "Restore check"}).json()["id"]
    collection = f"/api/v1/suppliers/{sid}/documents"
    headers = {"Content-Type": "application/pdf", "X-Filename": "source.pdf"}
    pdf = make_pdf({"pages": ["Bank verification letter"], "media": ["native"]})
    key = admin.post(collection, headers=headers, content=pdf).json()["id"]

    def unavailable(*_args):
        raise OSError("simulated local disk failure")

    monkeypatch.setattr(PrivateFiles, "put", unavailable)
    response = admin.post(collection + "?replaces=" + key, headers=headers, content=pdf)
    assert response.status_code == 503
    assert [r["id"] for r in admin.get(collection).json()] == [key]
    assert admin.get(f"{collection}/{key}").content == pdf
    assert len(admin.get(f"{collection}/{key}/processing").json()) == 1


def test_encrypted_and_zero_page_pdfs_never_reach_storage(accounts):
    from io import BytesIO

    from pypdf import PdfWriter

    client = accounts["operator"]
    sid = client.post("/api/v1/suppliers", json={"name": "PDF validation"}).json()["id"]
    docs = f"/api/v1/suppliers/{sid}/documents"
    for locked in (False, True):
        writer = PdfWriter()
        if locked:
            writer.add_blank_page(width=100, height=100)
            writer.encrypt("fictional-test-password")
        buffer = BytesIO()
        writer.write(buffer)
        reply = client.post(
            docs,
            headers={"Content-Type": "application/pdf", "X-Filename": "sample.pdf"},
            content=buffer.getvalue(),
        )
        assert reply.status_code == 422
    assert client.get(docs).json() == []
