"""Health check route for readiness probes."""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.schemas.chat import HealthResponse
from app.services.assistant_service import check_handbook_ready

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse | JSONResponse:
    """Report healthy when the handbook is loaded, else 503 unhealthy."""
    if not check_handbook_ready():
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "handbook_loaded": False},
        )
    return HealthResponse(status="healthy", handbook_loaded=True)
