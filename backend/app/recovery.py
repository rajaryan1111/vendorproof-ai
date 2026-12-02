"""Encrypted, coordinated DB/object backup and restore into empty destinations."""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
from sqlalchemy.engine import make_url

from .config import Settings
from .intelligence.limits import MAX_BYTES
from .private_files import PrivateFiles


def db_params(settings):
    url = make_url(str(settings.database_url))
    return {
        k: v
        for k, v in {
            "dbname": url.database,
            "host": url.host,
            "port": url.port,
            "user": url.username,
            "password": url.password,
            **url.query,
        }.items()
        if v is not None
    }


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inventory(conn):
    return {
        f"{org}/{doc}": sha
        for org, doc, sha in conn.execute(
            "SELECT organization_id,id,digest FROM documents"
        )
    }


def canonical_uuid(name):
    try:
        return str(UUID(name)) == name
    except ValueError:
        return False


def reconcile(settings):
    """Compare one quiescent database inventory with its configured private root."""
    store = PrivateFiles(settings.storage_root)
    counts = {
        "referenced": 0,
        "missing": 0,
        "damaged": 0,
        "orphaned": 0,
        "unexpected": 0,
    }
    with psycopg.connect(**db_params(settings)) as conn:
        conn.execute("LOCK TABLE documents IN SHARE MODE NOWAIT")
        files = inventory(conn)
        counts["referenced"] = len(files)
        for key, sha in files.items():
            try:
                with store.reader(*key.split("/")) as stream:
                    data = stream.read(MAX_BYTES + 1)
                counts["damaged"] += (
                    len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != sha
                )
            except FileNotFoundError:
                counts["missing"] += 1
            except OSError:
                counts["damaged"] += 1
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        root = os.open(store.root, flags)
        try:
            for tenant in os.listdir(root):
                if not canonical_uuid(tenant) or not stat.S_ISDIR(
                    os.stat(tenant, dir_fd=root, follow_symlinks=False).st_mode
                ):
                    counts["unexpected"] += 1
                    continue
                directory = os.open(tenant, flags, dir_fd=root)
                try:
                    for name in os.listdir(directory):
                        if not canonical_uuid(name) or not stat.S_ISREG(
                            os.stat(
                                name, dir_fd=directory, follow_symlinks=False
                            ).st_mode
                        ):
                            counts["unexpected"] += 1
                        elif f"{tenant}/{name}" not in files:
                            counts["orphaned"] += 1
                finally:
                    os.close(directory)
        finally:
            os.close(root)
    return counts


def backup(settings, dest, recipient, days):
    if not 1 <= days <= 3650 or not recipient.startswith("age1"):
        raise ValueError("Set a backup recipient and retention days")
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    if dest.stat().st_mode & 0o077:
        raise ValueError("Backup directory must be private")
    params = db_params(settings)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    name = f"vendorproof-{stamp}-{uuid4().hex}.age"
    with (
        tempfile.TemporaryDirectory() as stage,
        tempfile.TemporaryDirectory(dir=dest) as sealed,
    ):
        stage = Path(stage)
        with psycopg.connect(**params) as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            snapshot = conn.execute("SELECT pg_export_snapshot()").fetchone()
            if snapshot is None:
                raise ValueError("Failed to export database snapshot")
            files = inventory(conn)
            subprocess.run(
                [
                    "pg_dump",
                    "-Fc",
                    "--dbname",
                    params["dbname"],
                    "--no-owner",
                    "--no-acl",
                    "--exclude-table-data=sessions",
                    "--exclude-table-data=login_limits",
                    "--exclude-table-data=worker_health",
                    "--snapshot",
                    snapshot[0],
                    "-f",
                    str(stage / "database.dump"),
                ],
                env=restore_env(params),
                stderr=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                check=True,
            )
        with tarfile.open(stage / "bundle", "w") as bundle:
            bundle.add(stage / "database.dump", arcname="database.dump")
            for key, sha in files.items():
                with PrivateFiles(settings.storage_root).reader(
                    *key.split("/")
                ) as stream:
                    data = stream.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != sha:
                    raise ValueError("Private object failed integrity check")
                entry = tarfile.TarInfo("objects/" + key)
                entry.size, entry.mode = len(data), 0o600
                bundle.addfile(entry, io.BytesIO(data))
        subprocess.run(
            [
                "age",
                "-r",
                recipient,
                "-o",
                str(Path(sealed) / "encrypted"),
                str(stage / "bundle"),
            ],
            stderr=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        os.chmod(Path(sealed) / "encrypted", 0o600)
        os.replace(Path(sealed) / "encrypted", dest / name)
    cutoff = time.time() - days * 86400
    for old in dest.glob("vendorproof-*.age"):
        if (
            re.fullmatch(r"vendorproof-\d{8}T\d{6}Z-[a-f0-9]{32}\.age", old.name)
            and old != dest / name
            and old.stat().st_mtime < cutoff
        ):
            old.unlink()
    return dest / name


def restore(settings, archive, identity, root, expected_digest):
    if (
        not re.fullmatch(r"[a-f0-9]{64}", expected_digest)
        or digest(archive) != expected_digest
    ):
        raise ValueError("Archive digest differs from recovery inventory")
    params = db_params(settings)
    if root.exists():
        raise ValueError("Restore requires a new object directory")
    with psycopg.connect(**params) as conn:
        existing = conn.execute(
            "SELECT EXISTS(SELECT FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT LIKE 'pg_%' AND n.nspname!='information_schema' AND c.relkind IN ('r','p','v','S'))"
        ).fetchone()
        if existing is None or existing[0]:
            raise ValueError("Restore requires an empty database")
    with tempfile.TemporaryDirectory(dir=root.parent) as stage:
        stage = Path(stage)
        subprocess.run(
            [
                "age",
                "-d",
                "-i",
                str(identity),
                "-o",
                str(stage / "bundle"),
                str(archive),
            ],
            stderr=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        objects = stage / "objects"
        objects.mkdir(mode=0o700)
        with tarfile.open(stage / "bundle", "r:") as bundle:
            for entry in bundle:
                parts = entry.name.split("/")
                if not entry.isfile() or not (
                    parts == ["database.dump"]
                    or len(parts) == 3
                    and parts[0] == "objects"
                    and all(str(UUID(x)) == x for x in parts[1:])
                ):
                    raise ValueError("Invalid recovery archive member")
                path = stage / entry.name
                path.parent.mkdir(mode=0o700, exist_ok=True)
                source = bundle.extractfile(entry)
                if source is None:
                    raise ValueError("Missing recovery archive member")
                with source, path.open("xb") as out:
                    shutil.copyfileobj(source, out)
                path.chmod(0o600)
        subprocess.run(
            [
                "pg_restore",
                "--exit-on-error",
                "--single-transaction",
                "--no-owner",
                "--no-acl",
                "--dbname",
                params["dbname"],
                str(stage / "database.dump"),
            ],
            env=restore_env(params),
            stderr=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        with psycopg.connect(**params) as conn:
            files = inventory(conn)
            if len(files) != sum(1 for p in objects.glob("*/*") if p.is_file()) or any(
                digest(objects / key) != sha for key, sha in files.items()
            ):
                raise ValueError("Restored DB and private objects disagree")
        objects.rename(root)
    return len(files)


def restore_env(params):
    keys = {
        "user": "PGUSER",
        "password": "PGPASSWORD",
        "host": "PGHOST",
        "port": "PGPORT",
        "sslmode": "PGSSLMODE",
        "sslrootcert": "PGSSLROOTCERT",
    }
    return {
        **os.environ,
        **{env: str(params[k]) for k, env in keys.items() if k in params},
    }


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("reconcile")
    b = sub.add_parser("backup")
    b.add_argument("--destination", required=True, type=Path)
    b.add_argument("--recipient", required=True)
    b.add_argument("--days", required=True, type=int)
    r = sub.add_parser("restore")
    for opt in ("archive", "identity", "objects"):
        r.add_argument("--" + opt, type=Path, required=True)
    r.add_argument("--sha256", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        run_action(args)
    except (
        OSError,
        ValueError,
        psycopg.Error,
        subprocess.SubprocessError,
        tarfile.TarError,
        EOFError,
    ) as exc:
        print(
            json.dumps(
                {"event": args.action, "outcome": "failed", "error": type(exc).__name__}
            ),
            file=sys.stderr,
        )
        raise SystemExit(1) from None


def run_action(args):
    if args.action == "reconcile":
        counts = reconcile(Settings())
        print(json.dumps(counts))
        raise SystemExit(
            int(
                any(counts[k] for k in ("missing", "damaged", "orphaned", "unexpected"))
            )
        )
    if args.action == "backup":
        archive = backup(Settings(), args.destination, args.recipient, args.days)
        print(
            json.dumps(
                {"event": "snapshot", "name": archive.name, "sha256": digest(archive)}
            )
        )
    else:
        restore(Settings(), args.archive, args.identity, args.objects, args.sha256)
    print(json.dumps({"event": args.action, "outcome": "success"}))


if __name__ == "__main__":
    main()
