"""Schemas for the read-only employee handbook outline endpoint."""
from __future__ import annotations

from pydantic import BaseModel


class HandbookSection(BaseModel):
    """One active section inside a handbook chapter."""

    id: str
    title: str
    section: str
    body: str


class HandbookChapter(BaseModel):
    """One active chapter containing its intro and sections."""

    number: str
    title: str
    intro: str
    sections: list[HandbookSection]


class HandbookResponse(BaseModel):
    """Full active handbook structure parsed from $HANDBOOK_PATH."""

    title: str
    subtitle: str
    chapters: list[HandbookChapter]
