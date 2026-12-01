"""No-data entry point for measuring the parser boundary on a hosting platform."""

import asyncio
import logging
import os
import subprocess
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse

from .intelligence.child import isolated_command
from .public_coverage import router as public_coverage_router
from .public_limits import PublicBudget
from .public_review import router as public_review_router


def probe_outcome(result):
    if result.returncode == 0 and result.stdout.strip() == b"parser-ready":
        return "ready"
    error = result.stderr.lower()
    if b"namespace" in error and any(
        phrase in error
        for phrase in (
            b"operation not permitted",
            b"permission denied",
            b"no permissions",
            b"not allowed",
        )
    ):
        return "namespace_denied"
    if b"permission denied" in error or b"operation not permitted" in error:
        return "operation_denied"
    return "probe_failed"


@asynccontextmanager
async def lifespan(app):
    try:
        result = await asyncio.to_thread(
            subprocess.run,
            isolated_command("app.intelligence.probe"),
            capture_output=True,
            env={"PATH": os.defpath},
            timeout=15,
            check=False,
        )
        outcome = probe_outcome(result)
    except subprocess.TimeoutExpired:
        outcome = "probe_timeout"
    except OSError:
        outcome = "launcher_unavailable"
    logging.getLogger("uvicorn.error").info("Parser readiness: %s", outcome)
    app.state.isolated = outcome == "ready"
    yield


app = FastAPI(openapi_url=None, lifespan=lifespan)
public_access = [Depends(PublicBudget())]
app.include_router(public_coverage_router, dependencies=public_access)
app.include_router(public_review_router, dependencies=public_access)
headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


@app.get("/api/v1/health")
def platform_health():
    return JSONResponse(
        {"status": "validation_only", "parser_probe_passed": app.state.isolated},
        headers=headers,
    )


@app.api_route(
    "/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"]
)
def unavailable(path: str):
    return JSONResponse(
        {"error": {"code": "workspace_offline"}}, status_code=503, headers=headers
    )
