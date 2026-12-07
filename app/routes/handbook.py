"""Read-only handbook navigation endpoint."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.handbook import HandbookResponse
from app.services.assistant_service import HandbookUnavailableError, get_handbook_structure

router = APIRouter(prefix="/api", tags=["handbook"])


@router.get("/handbook", response_model=HandbookResponse)
def read_handbook() -> HandbookResponse:
    """Return active chapters and sections parsed from $HANDBOOK_PATH."""
    try:
        data = get_handbook_structure()
    except HandbookUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return HandbookResponse(**data)
