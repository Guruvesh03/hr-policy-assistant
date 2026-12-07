"""Thread-safe service wrapper around assistant.qa without duplicating retrieval logic."""
from __future__ import annotations

import threading

from assistant.qa import answer, load_handbook

_ASSISTANT_LOCK = threading.Lock()


class HandbookUnavailableError(RuntimeError):
    """Raised when the configured HR handbook file cannot be loaded."""


def check_handbook_ready() -> bool:
    """Return True if the active $HANDBOOK_PATH file exists and can be read."""
    try:
        with _ASSISTANT_LOCK:
            text = load_handbook()
    except FileNotFoundError:
        return False
    return bool(text.strip())


def ask_policy_assistant(question: str) -> dict[str, str | None]:
    """Call assistant.qa.answer() safely and hide filesystem paths on missing files."""
    try:
        with _ASSISTANT_LOCK:
            result = answer(question)
    except FileNotFoundError as exc:
        raise HandbookUnavailableError("HR handbook is currently unavailable.") from exc
    return {
        "answer": str(result.get("answer", "")),
        "section": result.get("section"),
    }
