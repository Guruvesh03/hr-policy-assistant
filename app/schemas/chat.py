"""Request and response schemas for chat and health endpoints."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatRequest(BaseModel):
    """Validated payload for asking an HR policy question."""

    model_config = ConfigDict(extra="forbid")
    question: str = Field(..., min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def reject_blank_question(cls, value: str) -> str:
        """Ensure whitespace-only strings are rejected as invalid input."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Question must not be blank.")
        return stripped


class ChatResponse(BaseModel):
    """Answer payload preserving assistant.answer() keys plus coverage status."""

    answer: str
    section: str | None
    status: Literal["answered", "not_covered"]


class HealthResponse(BaseModel):
    """Health check payload reporting handbook availability."""

    status: Literal["healthy", "unhealthy"]
    handbook_loaded: bool
