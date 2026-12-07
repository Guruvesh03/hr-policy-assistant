"""Thread-safe service wrapper around assistant.qa without duplicating retrieval logic."""
from __future__ import annotations

import re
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


def _is_superseded_block(heading: str, intro: str) -> bool:
    combined = f"{heading}\n{intro}".lower()
    return "superseded" in combined or "no longer in force" in combined


def get_handbook_structure() -> dict:
    """Parse active chapters and sections from the current handbook for UI navigation."""
    try:
        with _ASSISTANT_LOCK:
            text = load_handbook()
    except FileNotFoundError as exc:
        raise HandbookUnavailableError("HR handbook is currently unavailable.") from exc

    doc_title = "Employee Handbook"
    subtitle = ""
    chapters: list[dict] = []
    cur_chapter: dict | None = None
    cur_sec: dict | None = None

    def flush_sec() -> None:
        if cur_sec is None or cur_chapter is None:
            return
        body = "\n".join(cur_sec["lines"]).strip()
        intro = "\n".join(cur_chapter["intro_lines"]).strip()
        if not _is_superseded_block(f"{cur_chapter['heading']} {cur_sec['section']}", intro):
            cur_chapter["sections"].append({
                "id": cur_sec["id"],
                "title": cur_sec["title"],
                "section": cur_sec["section"],
                "body": body,
            })

    def flush_chapter() -> None:
        flush_sec()
        if cur_chapter is None or not cur_chapter["sections"]:
            return
        intro = "\n".join(cur_chapter["intro_lines"]).strip()
        if _is_superseded_block(cur_chapter["heading"], intro):
            return
        chapters.append({
            "number": cur_chapter["number"],
            "title": cur_chapter["title"],
            "intro": intro,
            "sections": cur_chapter["sections"],
        })

    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# ") and doc_title == "Employee Handbook":
            doc_title = s[2:].strip()
            continue
        h2 = re.match(r"^##\s+(.+)$", s)
        h3 = re.match(r"^###\s+(([A-Z]\.\d+|\d+\.\d+)\s+(.+))$", s)
        if h2:
            flush_chapter()
            cur_sec = None
            raw_h2 = h2.group(1).strip()
            if raw_h2.lower() == "contents":
                cur_chapter = None
                continue
            m_num = re.match(r"^(\d+)\.\s+(.+)$", raw_h2)
            num, ctitle = (m_num.group(1), m_num.group(2)) if m_num else ("", raw_h2)
            cur_chapter = {"number": num, "title": ctitle, "heading": raw_h2, "intro_lines": [], "sections": []}
            continue
        if h3 and cur_chapter is not None:
            flush_sec()
            cur_sec = {"id": h3.group(2).strip(), "section": h3.group(1).strip(), "title": h3.group(3).strip(), "lines": []}
            continue
        if cur_sec is not None:
            cur_sec["lines"].append(line)
        elif cur_chapter is not None:
            cur_chapter["intro_lines"].append(line)
        elif s and not subtitle and not cur_chapter and chapters == []:
            subtitle = s

    flush_chapter()
    return {"title": doc_title, "subtitle": subtitle, "chapters": chapters}
