from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from .auth import identity, writer
from .db import db, query
from .verification.passages import safe

router = APIRouter(prefix="/api/v1")


class Supplier(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=160)
    contact: str = Field(default="", max_length=240)


def lookup(conn, user, sid, lock=False):
    row = query(
        conn,
        "SELECT * FROM suppliers WHERE organization_id=:tenant AND id=:sid"
        + (" FOR UPDATE" if lock else ""),
        tenant=user.tenant,
        sid=sid,
    ).first()
    if not row:
        raise HTTPException(404)
    return row


def event(conn, user, sid, action):
    query(
        conn,
        "INSERT INTO activity(organization_id,supplier_id,actor,action) VALUES(:tenant,:sid,:actor,:action)",
        tenant=user.tenant,
        sid=sid,
        actor=user.actor,
        action=action,
    )


# Keep older cases with recorded actions visible until a human closes them.
LATEST_RUNS = """
  SELECT DISTINCT ON (supplier_id) id,supplier_id,created_at,checklist
  FROM verification_runs WHERE organization_id=:tenant
  ORDER BY supplier_id,created_at DESC,id DESC
"""
OPEN_WORK = """
  SELECT e.id,e.supplier_id,e.supplier,e.run_id,e.rule,e.outcome,e.severity,
         e.created_at,e.status,e.owner
  FROM latest r JOIN exception_queue e ON e.supplier_id=r.supplier_id
  WHERE e.organization_id=:tenant AND (e.run_id=r.id OR e.revision>0)
    AND e.status NOT IN ('dismissed','resolved')
"""
PRIORITY = (
    "CASE severity WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,created_at,id"
)


def supplier_rows(conn, tenant, condition, **params):
    # The caller supplies fixed SQL clauses; all user values remain bound parameters.
    return query(
        conn,
        f"""WITH latest AS ({LATEST_RUNS}), open_work AS ({OPEN_WORK}),
        pending AS (SELECT supplier_id,count(*) AS total FROM open_work GROUP BY supplier_id),
        activity_time AS (SELECT supplier_id,max(created_at) AS at FROM activity
                          WHERE organization_id=:tenant GROUP BY supplier_id),
        review_time AS (SELECT supplier_id,max(created_at) AS at FROM verification_reviews
                        WHERE organization_id=:tenant GROUP BY supplier_id),
        policy_time AS (SELECT supplier_id,max(created_at) AS at FROM verification_policies
                        WHERE organization_id=:tenant GROUP BY supplier_id),
        summary AS (
          SELECT s.*,coalesce(p.total,0) AS pending_issues,
            CASE WHEN r.id IS NULL THEN 'not_evaluated' WHEN p.total>0 THEN 'needs_review'
                 ELSE 'no_open_issues' END AS verification_status,
            CASE WHEN r.id IS NOT NULL THEN ARRAY(
              SELECT item->>'category' FROM jsonb_array_elements(r.checklist) item
              WHERE item->>'outcome'='missing_document' ORDER BY item->>'category'
            ) END AS missing_documents,
            greatest(s.updated_at,r.created_at,a.at,v.at,c.at) AS last_activity_at
          FROM suppliers s LEFT JOIN latest r ON r.supplier_id=s.id
          LEFT JOIN pending p ON p.supplier_id=s.id
          LEFT JOIN activity_time a ON a.supplier_id=s.id
          LEFT JOIN review_time v ON v.supplier_id=s.id
          LEFT JOIN policy_time c ON c.supplier_id=s.id
          WHERE s.organization_id=:tenant
        ) SELECT * FROM summary WHERE {condition}""",
        tenant=tenant,
        **params,
    )


@router.get("/suppliers")
def directory(
    q: str = Query("", max_length=160),
    archived: bool = False,
    page: int = Query(1, ge=1, le=1000000),
    verification: Literal[
        "all", "not_evaluated", "needs_review", "no_open_issues"
    ] = "all",
    sort: Literal["name", "updated", "issues"] = "name",
    paged: bool = False,
    user=Depends(identity, scope="function"),
    conn=Depends(db, scope="function"),
):
    ordering = {
        "name": "name,id",
        "updated": "last_activity_at DESC,name,id",
        "issues": "pending_issues DESC,name,id",
    }[sort]
    rows = [
        dict(row)
        for row in supplier_rows(
            conn,
            user.tenant,
            f"""archived=:archived AND (:verification='all' OR verification_status=:verification)
            AND (strpos(lower(name),lower(:q))>0 OR strpos(CAST(id AS text),lower(:q))>0)
            ORDER BY {ordering} LIMIT :limit OFFSET :skip""",
            archived=archived,
            verification=verification,
            q=q.strip(),
            limit=21 if paged else 20,
            skip=(page - 1) * 20,
        )
    ]
    return {"items": rows[:20], "has_next": len(rows) > 20} if paged else rows


@router.post("/suppliers", status_code=201)
def create(
    body: Supplier,
    user=Depends(writer, scope="function"),
    conn=Depends(db, scope="function"),
):
    row = query(
        conn,
        "INSERT INTO suppliers(organization_id,name,contact) VALUES(:tenant,:name,:contact) RETURNING *",
        tenant=user.tenant,
        **body.model_dump(),
    ).one()
    event(conn, user, row.id, "Created supplier")
    return dict(row)


def supplier_history(conn, user, sid, page):
    events = query(
        conn,
        """WITH events AS (
          SELECT 'a'||id AS key,actor,action,created_at,NULL::uuid AS finding_id,
                 NULL::text AS from_state,NULL::text AS status,NULL::text AS reason
          FROM activity WHERE organization_id=:tenant AND supplier_id=:sid
          UNION ALL
          SELECT 'p'||version,actor,'Saved verification policy v'||version,created_at,NULL,NULL,NULL,NULL
          FROM verification_policies WHERE organization_id=:tenant AND supplier_id=:sid
          UNION ALL
          SELECT 'v'||id,actor,'Ran verification (policy v'||policy_version||')',created_at,NULL,NULL,NULL,NULL
          FROM verification_runs WHERE organization_id=:tenant AND supplier_id=:sid
          UNION ALL
          SELECT 'r'||seq,actor,CASE kind WHEN 'assignment' THEN 'Updated exception ownership'
               WHEN 'comparison' THEN 'Compared verification runs' ELSE 'Recorded review decision' END,
               created_at,finding_id,from_state,status,reason
          FROM verification_reviews WHERE organization_id=:tenant AND supplier_id=:sid
        ) SELECT e.key,u.email AS actor,e.action,e.created_at,e.finding_id,e.from_state,e.status,e.reason
          FROM events e JOIN users u ON u.id=e.actor
          ORDER BY e.created_at DESC,e.key DESC LIMIT 21 OFFSET :skip""",
        tenant=user.tenant,
        sid=sid,
        skip=(page - 1) * 20,
    ).all()
    history = []
    for row in events[:20]:
        item = dict(row)
        reason = item.pop("reason")
        if reason and user.role in {"admin", "reviewer"}:
            item["reason"] = safe(reason)
        history.append(item)
    return {"history": history, "history_has_next": len(events) > 20}


@router.get("/suppliers/{sid}")
def detail(
    sid: UUID,
    workspace: bool = False,
    history_page: int = Query(1, ge=1, le=1000000),
    user=Depends(identity, scope="function"),
    conn=Depends(db, scope="function"),
):
    supplier = lookup(conn, user, sid)
    if not workspace:
        return dict(supplier)
    summary = supplier_rows(conn, user.tenant, "id=:sid", sid=sid).one()
    issues = query(
        conn,
        f"""WITH latest AS ({LATEST_RUNS}), open_work AS ({OPEN_WORK})
        SELECT * FROM open_work WHERE supplier_id=:sid ORDER BY {PRIORITY} LIMIT 5""",
        tenant=user.tenant,
        sid=sid,
    )
    return {
        **summary,
        "exceptions": [dict(i) for i in issues],
        **supplier_history(conn, user, sid, history_page),
    }


@router.patch("/suppliers/{sid}")
def update(
    sid: UUID,
    body: Supplier,
    user=Depends(writer, scope="function"),
    conn=Depends(db, scope="function"),
):
    if lookup(conn, user, sid, True).archived:
        raise HTTPException(409)
    row = query(
        conn,
        "UPDATE suppliers SET name=:name,contact=:contact,updated_at=now() WHERE id=:sid AND organization_id=:tenant RETURNING *",
        sid=sid,
        tenant=user.tenant,
        **body.model_dump(),
    ).one()
    event(conn, user, sid, "Updated supplier")
    return dict(row)


@router.delete("/suppliers/{sid}")
def archive(
    sid: UUID,
    user=Depends(writer, scope="function"),
    conn=Depends(db, scope="function"),
):
    if user.role != "admin":
        raise HTTPException(403)
    if not lookup(conn, user, sid, True).archived:
        query(
            conn,
            "UPDATE suppliers SET archived=true,updated_at=now() WHERE id=:sid AND organization_id=:tenant",
            sid=sid,
            tenant=user.tenant,
        )
        event(conn, user, sid, "Archived supplier")
    return {"archived": True}


@router.get("/dashboard")
def dashboard(
    user=Depends(identity, scope="function"), conn=Depends(db, scope="function")
):
    counts = query(
        conn,
        """SELECT count(*) total,count(*) FILTER(WHERE NOT archived) active,count(*) FILTER(WHERE archived) archived,
    (SELECT count(*) FROM documents WHERE organization_id=:tenant AND NOT archived) documents, (SELECT count(*) FROM documents d WHERE d.organization_id=:tenant AND NOT d.archived AND (SELECT state FROM processing_attempts j WHERE j.document_id=d.id ORDER BY attempt DESC LIMIT 1)='needs_review') needs_review FROM suppliers WHERE organization_id=:tenant""",
        tenant=user.tenant,
    ).one()
    recent = query(
        conn,
        "SELECT s.id AS supplier_id,s.name,a.action,a.created_at FROM activity a JOIN suppliers s ON s.id=a.supplier_id AND s.organization_id=a.organization_id WHERE a.organization_id=:tenant ORDER BY a.id DESC LIMIT 10",
        tenant=user.tenant,
    )
    work = query(
        conn,
        f"""WITH latest AS ({LATEST_RUNS}), open_work AS ({OPEN_WORK})
        SELECT w.*,count(*) OVER() AS total FROM open_work w
        JOIN suppliers s ON s.id=w.supplier_id AND s.organization_id=:tenant
        WHERE NOT s.archived ORDER BY
        CASE w.severity WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,w.created_at,w.id
        LIMIT 5""",
        tenant=user.tenant,
    ).all()
    return {
        "verification_pending": work[0].total if work else 0,
        "work_queue": [{k: v for k, v in row.items() if k != "total"} for row in work],
        **counts,
        "recent": [dict(r) for r in recent],
    }
