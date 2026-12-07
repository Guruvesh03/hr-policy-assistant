"""Pydantic request and response models for the HR policy API."""
from __future__ import annotations

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """Payload for asking an HR policy question."""

    question: str = Field(..., max_length=2000)


class AskResponse(BaseModel):
    """Answer payload preserving the assistant.answer() contract plus covered flag."""

    answer: str
    section: str | None
    covered: bool


class SectionItem(BaseModel):
    """Metadata for one active handbook section."""

    id: str
    title: str
    section: str


class SectionsResponse(BaseModel):
    """List of active handbook sections and parsed abbreviation count."""

    sections: list[SectionItem]
    abbreviations_count: int


class HealthResponse(BaseModel):
    """Service readiness payload for local checks and Render health probes."""

    status: str
    handbook_loaded: bool
    sections_count: int
