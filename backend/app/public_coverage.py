"""Public, stateless comparison of two inclusive calendar intervals."""

from datetime import date, timedelta
from html import escape

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse

router = APIRouter()
FIELDS = ("policy_start", "policy_end", "work_start", "work_end")
HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'",
}


def result_page(title, message, status):
    return HTMLResponse(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>VendorProof AI · Coverage check</title><link rel="stylesheet" href="/coverage.css">'
        '<main><p class="brand">VendorProof AI</p><article aria-label="Coverage check">'
        f"<h1>{escape(title)}</h1><p>{escape(message)}</p>"
        "<p>This checks dates only. Confirm the certificate, named insured and policy terms separately.</p>"
        '<a href="/coverage.html">Check another work period</a></article></main></html>',
        status_code=status,
        headers=HEADERS,
    )


@router.get("/api/v1/public/coverage")
def check_coverage(request: Request):
    params = request.query_params
    html = "text/html" in request.headers.get("accept", "")
    try:
        if set(params) != set(FIELDS) or len(params.multi_items()) != 4:
            raise ValueError
        values = [date.fromisoformat(params[k]) for k in FIELDS]
        if any(d.isoformat() != params[k] for k, d in zip(FIELDS, values, strict=True)):
            raise ValueError
        start, end, work_start, work_end = values
        if start > end or work_start > work_end:
            raise ValueError
    except ValueError:
        message = (
            "Enter four valid dates. Each end date must be on or after its start date."
        )
        if html:
            return result_page("Check the dates", message, 422)
        return JSONResponse({"error": message}, status_code=422, headers=HEADERS)

    duration = (work_end - work_start).days + 1
    overlap = max(0, (min(end, work_end) - max(start, work_start)).days + 1)
    gap = duration - overlap
    first = None
    if gap:
        first = (
            work_start
            if work_start < start or work_start > end
            else end + timedelta(days=1)
        )
    title = "Work dates fit" if not gap else "Coverage gap"
    unit = "day" if duration == 1 else "days"
    message = (
        f"The entire scheduled work period ({duration} {unit}) falls within the entered policy dates."
        if not first
        else f"{gap} of {duration} scheduled {unit} outside the entered policy dates. "
        f"The first uncovered day is {first.isoformat()}. Request a certificate covering the full work period."
    )
    if html:
        return result_page(title, message, 200)
    return JSONResponse(
        {
            "title": title,
            "message": message,
            "work_days": duration,
            "gap_days": gap,
            "first_gap": first.isoformat() if first else None,
        },
        headers=HEADERS,
    )
