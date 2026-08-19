"""Health endpoint. Reports readiness without leaking configuration values."""

from fastapi import APIRouter, Depends

from app.config import Settings
from app.dependencies import get_app_settings
from app.models.responses import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/api/health", response_model=HealthResponse)
async def health(settings: Settings = Depends(get_app_settings)) -> HealthResponse:
    return HealthResponse(status="ok", llm_configured=settings.llm_configured)
