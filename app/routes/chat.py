"""Chat route forwarding HR questions to assistant.qa.answer()."""
from __future__ import annotations

import logging
import os
import threading
import time
from collections import defaultdict, deque

from fastapi import APIRouter, HTTPException, Request

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.assistant_service import HandbookUnavailableError, ask_policy_assistant

logger = logging.getLogger("app.chat")
router = APIRouter(prefix="/api", tags=["chat"])

_RATE_LOCK = threading.Lock()
_REQUEST_LOG: dict[str, deque[float]] = defaultdict(deque)


def _client_key(request: Request) -> str:
    """Identify caller for rate limiting without persisting personal info."""
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    if forwarded:
        return forwarded
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(client_id: str) -> None:
    """Enforce a lightweight in-memory sliding-window request limit."""
    limit = int(os.environ.get("RATE_LIMIT_MAX", "60"))
    window = float(os.environ.get("RATE_LIMIT_WINDOW_SEC", "60"))
    now = time.monotonic()
    with _RATE_LOCK:
        hits = _REQUEST_LOG[client_id]
        while hits and now - hits[0] >= window:
            hits.popleft()
        if len(hits) >= limit:
            raise HTTPException(status_code=429, detail="Too many requests. Please try again shortly.")
        hits.append(now)


def reset_rate_limiter() -> None:
    """Clear in-memory rate-limit counters (used by unit tests)."""
    with _RATE_LOCK:
        _REQUEST_LOG.clear()


@router.post("/chat", response_model=ChatResponse)
def post_chat(payload: ChatRequest, request: Request) -> ChatResponse:
    """Answer an employee question using the active handbook."""
    _enforce_rate_limit(_client_key(request))
    try:
        result = ask_policy_assistant(payload.question)
    except HandbookUnavailableError as exc:
        logger.warning("chat_unavailable")
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    section = result["section"]
    status = "answered" if section is not None else "not_covered"
    logger.info("chat_completed status=%s", status)
    return ChatResponse(answer=result["answer"] or "", section=section, status=status)
