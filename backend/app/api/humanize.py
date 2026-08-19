"""Humanize and refine routes. Handlers stay thin - logic lives in the service."""

import logging

from fastapi import APIRouter, Depends

from app.dependencies import get_humanizer_service
from app.models.requests import HumanizeRequest, RefineRequest
from app.models.responses import HumanizeResponse
from app.services.humanizer import HumanizerService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["humanize"])


@router.post("/humanize", response_model=HumanizeResponse)
async def humanize(
    request: HumanizeRequest,
    service: HumanizerService = Depends(get_humanizer_service),
) -> HumanizeResponse:
    logger.info(
        "humanize request: %d chars, tone=%s, strength=%d",
        len(request.text),
        request.tone,
        request.strength,
    )
    return await service.humanize(request)


@router.post("/refine", response_model=HumanizeResponse)
async def refine(
    request: RefineRequest,
    service: HumanizerService = Depends(get_humanizer_service),
) -> HumanizeResponse:
    logger.info("refine request: %d chars, action=%s", len(request.text), request.action)
    return await service.refine(request)
