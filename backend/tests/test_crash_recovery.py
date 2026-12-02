"""Interrupt only disposable child processes. Parent observes the database and disk."""

import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from app import documents
from app.config import Settings
from app.db import engine_for
from app.intelligence import worker
from app.main import create_app
from app.private_files import PrivateFiles
from app.provision import provision
from app.recovery import backup, db_params, digest, reconcile, restore
from evaluation.v1.fixtures import make_pdf

HEADERS = {"Content-Type": "application/pdf", "X-Filename": "fictional.pdf"}


def child(stage):
    settings = Settings()
    request = json.load(sys.stdin)

    def interrupt(*args, **kwargs):
        os._exit(73)

    if stage in ("restore", "restore_before_publish"):
        run = subprocess.run

        def interrupt_restore(command, **kwargs):
            if stage == "restore" and command[0] == "pg_restore":
                interrupt()
            return run(command, **kwargs)

        subprocess.run = interrupt_restore
        if stage == "restore_before_publish":
            Path.rename = interrupt
        restore(
            settings,
            Path(request["archive"]),
            Path(request["identity"]),
            settings.storage_root,
            request["digest"],
        )
        return
    if stage == "worker":
        worker.execute = interrupt
        worker.run_one(engine_for(settings), settings, UUID(request["job"]))
        return
    if stage == "before_write":
        PrivateFiles.put = interrupt
    elif stage == "partial":
        fdopen = os.fdopen

        def partial(fd, mode, *args, **kwargs):
            if mode == "wb":
                os.write(fd, b"%PDF-")
                interrupt()
            return fdopen(fd, mode, *args, **kwargs)

        os.fdopen = partial
    elif stage == "cleanup":

        def fail_sync(fd):
            raise OSError("injected file sync failure")

        os.fsync = fail_sync
        os.unlink = interrupt
    elif stage in ("after_write", "queue", "archive"):
        owner, attr = {
            "after_write": (PrivateFiles, "put"),
            "queue": (documents, "enqueue"),
            "archive": (documents, "event"),
        }[stage]
        original = getattr(owner, attr)

        def perform_then_stop(*args, **kwargs):
            original(*args, **kwargs)
            interrupt()

        setattr(owner, attr, perform_then_stop)
    client = TestClient(create_app(settings), headers={"X-VP-Request": "1"})
    client.cookies.set("vp_session", request["session"])
    if stage == "archive":
        client.delete(request["url"])
    else:
        response = client.post(
            request["url"],
            headers=HEADERS,
            content=Path(request["sample"]).read_bytes(),
        )
        if stage == "postcommit" and response.status_code == 201:
            interrupt()


def test_crash_boundaries_and_recovery(tmp_path, drill_databases, monkeypatch):
    root = tmp_path / "objects"
    root.mkdir(mode=0o700)
    monkeypatch.setenv("VP_STORAGE_ROOT", str(root))
    settings = Settings(cookie_secure=False)
    client = TestClient(create_app(settings), headers={"X-VP-Request": "1"})
    pwd = secrets.token_urlsafe(32)
    email = "drill@example.invalid"
    with client.app.state.engine.begin() as conn:
        provision(conn, "drill", email, pwd, "admin")
    assert client.post(
        "/api/v1/login", json={"workspace": "drill", "email": email, "password": pwd}
    ).is_success
    sid = client.post("/api/v1/suppliers", json={"name": "Drill"}).json()["id"]
    docs = f"/api/v1/suppliers/{sid}/documents"
    pdf = make_pdf(
        {
            "pages": ["Company registration certificate\nLegal name: Fictional Drill"],
            "media": ["native"],
        }
    )
    sample = tmp_path / "sample.pdf"
    sample.write_bytes(pdf)
    key = client.post(docs, headers=HEADERS, content=pdf).json()["id"]
    tenant = client.get("/api/v1/account").json()["tenant"]
    original = root / tenant / key
    upload = docs + "?replaces=" + key + "&upload_id=" + str(uuid4())

    def crash(stage, url=upload, job=None):
        payload = {
            "session": client.cookies["vp_session"],
            "sample": str(sample),
            "url": url,
            "job": job,
        }
        proc = subprocess.run(
            [sys.executable, __file__, stage],
            check=False,
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=25,
            env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        )
        assert proc.returncode == 73, (stage, proc.returncode)

    # Reject a first-version upload at COMMIT, after its ordinary file write.
    with psycopg.connect(**db_params(settings)) as conn:
        conn.execute("""
          CREATE FUNCTION drill_reject_commit() RETURNS trigger LANGUAGE plpgsql AS $$
          BEGIN RAISE EXCEPTION 'synthetic commit failure'; END $$;
          CREATE CONSTRAINT TRIGGER drill_reject_insert AFTER INSERT ON documents
          DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION drill_reject_commit()
        """)
    with TestClient(
        client.app, raise_server_exceptions=False, headers={"X-VP-Request": "1"}
    ) as failing:
        failing.cookies.set("vp_session", client.cookies["vp_session"])
        rejected = failing.post(docs, headers=HEADERS, content=pdf)
        assert (
            rejected.status_code == 500
            and b"synthetic commit failure" not in rejected.content
        )
    with psycopg.connect(**db_params(settings)) as conn:
        conn.execute("DROP TRIGGER drill_reject_insert ON documents")
    assert [row["id"] for row in client.get(docs).json()] == [key]
    orphans = 1
    assert reconcile(settings)["orphaned"] == orphans
    for stage in (
        "queue",
        "before_write",
        "partial",
        "after_write",
        "cleanup",
        "archive",
    ):
        crash(stage, docs + "/" + key if stage == "archive" else upload)
        orphans += stage in ("partial", "after_write", "cleanup")
        assert reconcile(settings) == {
            "referenced": 1,
            "missing": 0,
            "damaged": 0,
            "orphaned": orphans,
            "unexpected": 0,
        }
        assert client.get(docs + "/" + key).content == pdf
        assert len(client.get(docs + "/" + key + "/processing").json()) == 1
        with psycopg.connect(**db_params(settings)) as conn:
            assert conn.execute(
                "SELECT count(*) FROM processing_attempts"
            ).fetchone() == (1,)
    crash("postcommit")
    document = client.post(upload, headers=HEADERS, content=pdf).json()["id"]
    assert client.post(upload, headers=HEADERS, content=pdf).json()["id"] == document
    assert (
        client.post(
            upload, headers={**HEADERS, "X-Filename": "other.pdf"}, content=pdf
        ).status_code
        == 409
    )
    assert [r["id"] for r in client.get(docs).json()] == [document]
    attempts = docs + "/" + document + "/processing"
    jobs = client.get(attempts).json()
    assert len(jobs) == 1
    job = jobs[0]["id"]
    crash("worker", job=job)
    assert client.get(attempts).json()[0]["state"] == "processing"
    with psycopg.connect(**db_params(settings)) as conn:
        conn.execute(
            "UPDATE processing_attempts SET started_at=now()-interval '4 minutes' WHERE id=%s",
            (job,),
        )
    engine = client.app.state.engine
    assert not worker.run_one(engine, settings, UUID(job))
    assert client.get(attempts).json()[0]["error_code"] == "worker_interrupted"
    retry = attempts + "?after=" + job
    next_job = client.post(retry).json()["id"]
    assert client.post(retry).json()["id"] == next_job
    deadline = time.monotonic() + 10
    while not worker.run_one(engine, settings, UUID(next_job)):
        assert time.monotonic() < deadline, "Retry never became eligible"
        time.sleep(0.1)
    report = client.get(attempts + "/" + next_job).json()
    assert (
        report["version_digest"] == digest(original)
        and report["document_id"] == document
    )

    # Add another tenant only after the single-tenant crash counts have been checked.
    other_password = secrets.token_urlsafe(32)
    with engine.begin() as conn:
        provision(conn, "second", "second@example.invalid", other_password, "admin")
    second = TestClient(create_app(settings), headers={"X-VP-Request": "1"})
    second_login = {
        "workspace": "second",
        "email": "second@example.invalid",
        "password": other_password,
    }
    assert second.post("/api/v1/login", json=second_login).is_success
    second_sid = second.post(
        "/api/v1/suppliers", json={"name": "Second supplier"}
    ).json()["id"]
    second_docs = f"/api/v1/suppliers/{second_sid}/documents"
    second_pdf = make_pdf(
        {
            "pages": ["Insurance certificate for fictional second tenant"],
            "media": ["native"],
        }
    )
    second_key = second.post(second_docs, headers=HEADERS, content=second_pdf).json()[
        "id"
    ]
    assert reconcile(settings)["orphaned"] == 4
    with psycopg.connect(**db_params(settings)) as writer:
        writer.execute("LOCK TABLE documents IN ROW EXCLUSIVE MODE")
        with pytest.raises(psycopg.errors.LockNotAvailable):
            reconcile(settings)
    identity = tmp_path / "identity"
    subprocess.run(["age-keygen", "-o", str(identity)], check=True, capture_output=True)
    recipient = subprocess.check_output(
        ["age-keygen", "-y", str(identity)], text=True
    ).strip()
    archive = backup(settings, tmp_path / "vault", recipient, 1)
    restored = tmp_path / "restored"
    target = Settings(database_url=drill_databases[1], storage_root=restored)
    interrupted = subprocess.run(
        [sys.executable, __file__, "restore"],
        env={
            **os.environ,
            "VP_DATABASE_URL": drill_databases[1],
            "VP_STORAGE_ROOT": str(restored),
            "PYTHONPATH": str(Path(__file__).resolve().parents[1]),
        },
        input=json.dumps(
            {
                "archive": str(archive),
                "identity": str(identity),
                "digest": digest(archive),
            }
        ),
        text=True,
        capture_output=True,
        timeout=15,
        check=False,
    )
    assert interrupted.returncode == 73 and not restored.exists()
    assert restore(target, archive, identity, restored, digest(archive)) == 3
    for _ in range(2):
        assert reconcile(target) == {
            "referenced": 3,
            "missing": 0,
            "damaged": 0,
            "orphaned": 0,
            "unexpected": 0,
        }
        assert (
            (restored / tenant / key).read_bytes()
            == (restored / tenant / document).read_bytes()
            == pdf
        )
    with TestClient(
        create_app(target.model_copy(update={"cookie_secure": False})),
        headers={"X-VP-Request": "1"},
    ) as recovered:
        assert recovered.post("/api/v1/login", json=second_login).is_success
        assert recovered.get(second_docs + "/" + second_key).content == second_pdf
        assert recovered.get(docs + "/" + document).status_code == 404
        assert recovered.post(
            "/api/v1/login",
            json={"workspace": "drill", "email": email, "password": pwd},
        ).is_success
        assert recovered.get(docs + "/" + document).content == pdf
        assert recovered.get(second_docs + "/" + second_key).status_code == 404
    second.close()
    second.app.state.engine.dispose()
    with pytest.raises(ValueError, match="new object directory"):
        restore(target, archive, identity, restored, digest(archive))
    stored = restored / tenant / document
    stored.write_bytes(b"damaged")
    assert reconcile(target)["damaged"] == 1
    stored.unlink()
    assert reconcile(target)["missing"] == 1
    stored.symlink_to(original)
    counts = reconcile(target)
    assert counts["damaged"] == counts["unexpected"] == 1
    with pytest.raises(OSError):
        backup(target, tmp_path / "vault", recipient, 1)
    assert original.read_bytes() == pdf
    engine.dispose()


def test_interruption_after_database_restore_keeps_target_offline(
    tmp_path, drill_databases
):
    root = tmp_path / "source"
    root.mkdir(mode=0o700)
    source = Settings(database_url=drill_databases[0], storage_root=root)
    target = Settings(
        database_url=drill_databases[1], storage_root=tmp_path / "new-root"
    )
    identity = tmp_path / "identity"
    subprocess.run(["age-keygen", "-o", str(identity)], check=True, capture_output=True)
    recipient = subprocess.check_output(
        ["age-keygen", "-y", str(identity)], text=True
    ).strip()
    archive = backup(source, tmp_path / "vault", recipient, 1)
    result = subprocess.run(
        [sys.executable, __file__, "restore_before_publish"],
        input=json.dumps(
            {
                "archive": str(archive),
                "identity": str(identity),
                "digest": digest(archive),
            }
        ),
        env={
            **os.environ,
            "VP_DATABASE_URL": drill_databases[1],
            "VP_STORAGE_ROOT": str(target.storage_root),
            "PYTHONPATH": str(Path(__file__).resolve().parents[1]),
        },
        text=True,
        capture_output=True,
        check=False,
        timeout=20,
    )
    assert result.returncode == 73 and not target.storage_root.exists()
    with psycopg.connect(**db_params(target)) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone() == (
            "007_upload_retry",
        )
    with pytest.raises(ValueError, match="empty database"):
        restore(target, archive, identity, target.storage_root, digest(archive))


def test_recovery_failure_log_omits_private_path(tmp_path):
    marker = "fictional-supplier-marker"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "app.recovery",
            "restore",
            "--archive",
            str(tmp_path / marker),
            "--identity",
            str(tmp_path / "identity"),
            "--objects",
            str(tmp_path / "unused"),
            "--sha256",
            "0" * 64,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1 and not result.stdout
    assert json.loads(result.stderr) == {
        "event": "restore",
        "outcome": "failed",
        "error": "FileNotFoundError",
    }


if __name__ == "__main__":
    child(sys.argv[1])
