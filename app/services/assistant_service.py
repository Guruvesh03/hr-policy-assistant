"""Thread-safe service wrapper around assistant.qa and assistant.retrieval."""
from __future__ import annotations

import re
import threading

from assistant.qa import answer, load_handbook
from assistant.retrieval import parse_sections

_ASSISTANT_LOCK = threading.Lock()


class HandbookUnavailableError(RuntimeError):
    """Raised when the configured HR handbook file cannot be loaded."""


class SectionNotFoundError(LookupError):
    """Raised when a requested handbook section ID does not exist or is superseded."""


def _load_handbook_text() -> str:
    """Read active handbook text safely and hide filesystem paths on errors."""
    try:
        with _ASSISTANT_LOCK:
            text = load_handbook()
    except FileNotFoundError as exc:
        raise HandbookUnavailableError("HR handbook is currently unavailable.") from exc
    if not text.strip():
        raise HandbookUnavailableError("HR handbook is currently unavailable.")
    return text


def check_handbook_ready() -> bool:
    """Return True if the active $HANDBOOK_PATH file exists and is non-empty."""
    try:
        return bool(_load_handbook_text())
    except HandbookUnavailableError:
        return False


def ask_policy_assistant(question: str) -> dict[str, str | None]:
    """Call assistant.qa.answer() safely under a thread lock."""
    _load_handbook_text()
    try:
        with _ASSISTANT_LOCK:
            result = answer(question)
    except FileNotFoundError as exc:
        raise HandbookUnavailableError("HR handbook is currently unavailable.") from exc
    return {
        "answer": str(result.get("answer", "")),
        "section": result.get("section"),
    }


def _extract_doc_header_and_chapters(text: str) -> tuple[str, str, dict[str, str]]:
    """Extract document title, subtitle, and chapter-number-to-title map."""
    doc_title = "Employee Handbook"
    subtitle = ""
    chapters: dict[str, str] = {}
    saw_h2 = False

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# ") and doc_title == "Employee Handbook":
            doc_title = stripped[2:].strip()
            continue
        h2 = re.match(r"^##\s+(.+)$", stripped)
        if h2:
            saw_h2 = True
            raw = h2.group(1).strip()
            m_num = re.match(r"^(\d+)\.\s+(.+)$", raw)
            if m_num:
                chapters[m_num.group(1)] = m_num.group(2).strip()
            continue
        if stripped and not saw_h2 and not subtitle:
            subtitle = stripped
    return doc_title, subtitle, chapters


def _attach_chapter_meta(sec: dict, chapters: dict[str, str]) -> dict:
    """Attach chapter metadata to one section dict produced by retrieval.parse_sections."""
    sec_id = sec["id"]
    ch_num = sec_id.split(".", 1)[0] if "." in sec_id else ""
    ch_title = chapters.get(ch_num, "Appendix" if ch_num.isalpha() else "General")
    return {
        "id": sec_id,
        "title": sec["title"],
        "section": sec["section"],
        "chapter_number": ch_num,
        "chapter_title": ch_title,
        "body": sec["full_body"] if sec["full_body"] else sec["body"],
    }


def get_handbook_sections() -> dict:
    """Return active section metadata derived directly from retrieval.parse_sections."""
    text = _load_handbook_text()
    doc_title, subtitle, chapters = _extract_doc_header_and_chapters(text)
    sections, _ = parse_sections(text)
    meta_list = [
        {k: v for k, v in _attach_chapter_meta(sec, chapters).items() if k != "body"}
        for sec in sections
    ]
    return {"title": doc_title, "subtitle": subtitle, "sections": meta_list}


def get_handbook_section_detail(section_id: str) -> dict:
    """Return one active section's content derived from retrieval.parse_sections."""
    text = _load_handbook_text()
    _, _, chapters = _extract_doc_header_and_chapters(text)
    sections, _ = parse_sections(text)
    target = section_id.strip()
    for sec in sections:
        if sec["id"].lower() == target.lower():
            return _attach_chapter_meta(sec, chapters)
    raise SectionNotFoundError("Section not found.")
