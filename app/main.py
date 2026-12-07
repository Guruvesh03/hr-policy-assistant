"""FastAPI web server wrapping the BM25 HR policy assistant."""
from __future__ import annotations

import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from assistant.qa import answer, load_handbook
from assistant.retrieval import parse_sections
from app.schemas import (
    AskRequest,
    AskResponse,
    HealthResponse,
    SectionItem,
    SectionsResponse,
)

ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT / "static"
_INDEX_LOCK = threading.Lock()

app = FastAPI(title="HR Policy Assistant", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def add_security_headers(request: Request, call_next) -> Response:
    """Attach basic browser security headers to every HTTP response."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _read_active_sections() -> tuple[list[dict], dict[str, str]]:
    """Read and parse active handbook sections safely using $HANDBOOK_PATH."""
    with _INDEX_LOCK:
        text = load_handbook()
    return parse_sections(text)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Serve the single-page HTML5 frontend."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Report service and handbook availability without exposing local paths."""
    try:
        sections, _ = _read_active_sections()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Handbook is not available.") from exc
    return HealthResponse(status="ok", handbook_loaded=True, sections_count=len(sections))


@app.get("/api/sections", response_model=SectionsResponse)
def list_sections() -> SectionsResponse:
    """Return active (non-superseded) handbook headings for the UI topic browser."""
    try:
        sections, abbrevs = _read_active_sections()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Handbook is not available.") from exc
    items = [SectionItem(id=s["id"], title=s["title"], section=s["section"]) for s in sections]
    return SectionsResponse(sections=items, abbreviations_count=len(abbrevs))


@app.post("/api/ask", response_model=AskResponse)
def ask_question(payload: AskRequest) -> AskResponse:
    """Answer an employee question strictly from the active handbook."""
    try:
        with _INDEX_LOCK:
            result = answer(payload.question)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Handbook is not available.") from exc
    section = result.get("section")
    return AskResponse(
        answer=str(result.get("answer", "")),
        section=section,
        covered=section is not None,
    )
