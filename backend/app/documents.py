import hashlib
import os
import re
import subprocess
from uuid import UUID, uuid4, uuid5

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from .auth import identity, writer
from .db import db, query
from .intelligence.child import command
from .intelligence.jobs import enqueue
from .intelligence.limits import MAX_BYTES
from .private_files import PrivateFiles
from .resolution.service import validate_upload
from .safety import scan
from .suppliers import event, lookup

router = APIRouter(prefix="/api/v1/suppliers/{sid}/documents")


def validate_pdf(data, settings):
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise HTTPException(415)
    try:
        result = subprocess.run(
            command("app.intelligence.validate", settings),
            check=False,
            input=data,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=12,
            env={"PATH": os.defpath},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HTTPException(503) from exc
    if result.returncode:
        raise HTTPException(422)


def document(conn, user, sid, key):
    row = query(
        conn,
        "SELECT * FROM documents WHERE id=:key AND organization_id=:tenant AND supplier_id=:sid AND NOT archived",
        key=key,
        tenant=user.tenant,
        sid=sid,
    ).first()
    if not row:
        raise HTTPException(404)
    return row


@router.get("")
def documents(
    sid: UUID,
    page: int = Query(1, ge=1, le=1000000),
    paged: bool = False,
    user=Depends(identity, scope="function"),
    conn=Depends(db, scope="function"),
):
    lookup(conn, user, sid)
    rows = [
        {**r, "status": "stored"}
        for r in query(
            conn,
            "SELECT id,filename,bytes,created_at,replaces FROM documents WHERE organization_id=:tenant AND supplier_id=:sid AND NOT archived ORDER BY created_at DESC,id LIMIT :limit OFFSET :offset",
            limit=21 if paged else 20,
            offset=(page - 1) * 20,
            tenant=user.tenant,
            sid=sid,
        )
    ]

    return {"items": rows[:20], "has_next": len(rows) > 20} if paged else rows


@router.post("", status_code=201)
async def upload(
    sid: UUID,
    request: Request,
    replaces: UUID | None = None,
    finding_id: UUID | None = None,
    request_id: UUID | None = None,
    upload_id: UUID | None = None,
    x_filename: str = Header(max_length=160),
    user=Depends(writer, scope="function"),
    conn=Depends(db, scope="function"),
):
    if (
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]*\.pdf", x_filename, re.IGNORECASE)
        or request.headers.get("content-type") != "application/pdf"
    ):
        raise HTTPException(415)
    if lookup(conn, user, sid).archived:
        raise HTTPException(409)
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413)
        data.extend(chunk)
    scanned = await run_in_threadpool(scan, data, request.app.state.settings)
    await run_in_threadpool(validate_pdf, data, request.app.state.settings)
    if lookup(conn, user, sid, True).archived:
        raise HTTPException(409)
    digest = hashlib.sha256(data).hexdigest()
    token = uuid5(user.actor, str(upload_id)) if upload_id else None
    if token:
        if finding_id or request_id:
            raise HTTPException(422)
        previous = query(
            conn,
            """SELECT id, digest, replaces, filename, archived FROM documents
               WHERE organization_id=:tenant AND supplier_id=:sid AND intake_token=:token""",
            tenant=user.tenant,
            sid=sid,
            token=token,
        ).first()
        if previous:
            if previous.archived or (
                previous.digest,
                previous.replaces,
                previous.filename,
            ) != (digest, replaces, x_filename):
                raise HTTPException(409)
            return {"id": previous.id, "status": "stored"}
    if finding_id or request_id:
        duplicate = validate_upload(
            conn, user, sid, finding_id, request_id, replaces, digest
        )
        if duplicate:
            return {"id": duplicate, "status": "stored"}
    if replaces:
        document(conn, user, sid, replaces)
        query(
            conn,
            "UPDATE documents SET archived=true WHERE id=:key AND organization_id=:tenant",
            key=replaces,
            tenant=user.tenant,
        )
    key = uuid4()
    query(
        conn,
        "INSERT INTO documents(id,organization_id,supplier_id,filename,bytes,digest,replaces,scanned_digest,intake_token) VALUES(:key,:tenant,:sid,:name,:size,:digest,:replaces,:scan,:token)",
        key=key,
        tenant=user.tenant,
        sid=sid,
        name=x_filename,
        size=len(data),
        digest=digest,
        scan=digest if scanned else None,
        token=token,
        replaces=replaces,
    )
    if finding_id:
        query(
            conn,
            """INSERT INTO exception_corrections(organization_id,supplier_id,finding_id,request_id,document_id,actor)
        VALUES(:tenant,:sid,:fid,:request,:doc,:actor)""",
            tenant=user.tenant,
            sid=sid,
            fid=finding_id,
            request=request_id,
            doc=key,
            actor=user.actor,
        )
    event(conn, user, sid, "Replaced document" if replaces else "Uploaded document")
    enqueue(conn, user.tenant, sid, key, user.actor)
    try:
        await run_in_threadpool(
            PrivateFiles(request.app.state.settings.storage_root).put,
            user.tenant,
            key,
            data,
        )
    except OSError as exc:
        raise HTTPException(503) from exc
    return {"id": key, "status": "stored"}


@router.get("/{key}")
def download(
    sid: UUID,
    key: UUID,
    request: Request,
    user=Depends(identity, scope="function"),
    conn=Depends(db, scope="function"),
):
    row = document(conn, user, sid, key)
    if user.role != "admin":
        raise HTTPException(403)
    settings = request.app.state.settings
    if settings.environment == "production" and row.scanned_digest != row.digest:
        raise HTTPException(409)
    try:
        with PrivateFiles(settings.storage_root).reader(user.tenant, key) as stream:
            data = stream.read(MAX_BYTES + 1)
    except FileNotFoundError as exc:
        raise HTTPException(409) from exc
    except OSError as exc:
        raise HTTPException(503) from exc
    if len(data) != row.bytes or hashlib.sha256(data).hexdigest() != row.digest:
        raise HTTPException(409)
    return Response(
        data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{row.filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.delete("/{key}")
def archive(
    sid: UUID,
    key: UUID,
    user=Depends(writer, scope="function"),
    conn=Depends(db, scope="function"),
):
    if lookup(conn, user, sid, True).archived:
        raise HTTPException(409)
    document(conn, user, sid, key)
    query(
        conn,
        "UPDATE documents SET archived=true WHERE id=:key AND organization_id=:tenant",
        key=key,
        tenant=user.tenant,
    )
    event(conn, user, sid, "Archived document")
    return {"archived": True}
