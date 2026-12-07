"""Schemas for the read-only employee handbook navigation endpoints."""
from __future__ import annotations

from pydantic import BaseModel


class HandbookSectionMeta(BaseModel):
    """Metadata for one active handbook section without body text."""

    id: str
    title: str
    section: str
    chapter_number: str
    chapter_title: str


class HandbookSectionsResponse(BaseModel):
    """Dynamic handbook title, subtitle, and active section metadata list."""

    title: str
    subtitle: str
    sections: list[HandbookSectionMeta]


class HandbookSectionDetail(BaseModel):
    """Full content for a single active handbook section."""

    id: str
    title: str
    section: str
    chapter_number: str
    chapter_title: str
    body: str
