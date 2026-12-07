"""FastAPI application entrypoint, security middleware, and error handlers."""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.routes.chat import router as chat_router
from app.routes.handbook import router as handbook_router
from app.routes.health import router as health_router

logger = logging.getLogger("app.main")
ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT / "static"
MAX_REQUEST_BYTES = 8192

app = FastAPI(title="HR Policy Assistant", version="1.0.0")
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(handbook_router)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        """Serve the frontend entrypoint when static assets are present."""
        return FileResponse(STATIC_DIR / "index.html")


async def _read_bounded_body(request: Request, limit: int) -> bytes | None:
    """Stream request body up to `limit` bytes; return None if exceeded."""
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            return None
        chunks.append(chunk)
    body = b"".join(chunks)
    request._body = body
    return body


@app.middleware("http")
async def enforce_request_size_and_headers(request: Request, call_next) -> Response:
    """Reject oversized bodies cleanly and attach defensive HTTP security headers."""
    content_len = request.headers.get("content-length")
    if content_len:
        try:
            if int(content_len) > MAX_REQUEST_BYTES:
                return JSONResponse(status_code=413, content={"detail": "Request payload is too large."})
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
    if request.method in {"POST", "PUT", "PATCH"}:
        if await _read_bounded_body(request, MAX_REQUEST_BYTES) is None:
            return JSONResponse(status_code=413, content={"detail": "Request payload is too large."})

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
    )
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Prevent internal stack traces or filesystem details from reaching clients."""
    logger.error("unhandled_server_error type=%s", type(exc).__name__)
    return JSONResponse(status_code=500, content={"detail": "An unexpected internal error occurred."})
