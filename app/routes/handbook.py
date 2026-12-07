"""Read-only handbook navigation endpoints backed by retrieval.parse_sections."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Path as ApiPath

from app.schemas.handbook import HandbookSectionDetail, HandbookSectionsResponse
from app.services.assistant_service import (
    HandbookUnavailableError,
    SectionNotFoundError,
    get_handbook_section_detail,
    get_handbook_sections,
)

router = APIRouter(prefix="/api/handbook", tags=["handbook"])


@router.get("/sections", response_model=HandbookSectionsResponse)
def list_handbook_sections() -> HandbookSectionsResponse:
    """Return active chapter and section metadata from the configured handbook."""
    try:
        data = get_handbook_sections()
    except HandbookUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return HandbookSectionsResponse(**data)


@router.get("/sections/{section_id}", response_model=HandbookSectionDetail)
def get_handbook_section(
    section_id: str = ApiPath(
        ...,
        min_length=3,
        max_length=16,
        pattern=r"^[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)+$",
    ),
) -> HandbookSectionDetail:
    """Return full content for one active handbook section ID."""
    try:
        data = get_handbook_section_detail(section_id)
    except HandbookUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except SectionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return HandbookSectionDetail(**data)
