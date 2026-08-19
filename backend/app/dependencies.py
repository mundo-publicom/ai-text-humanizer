"""Shared FastAPI dependencies.

The provider is created once at startup and reused so the underlying HTTP
connection pool is shared across requests.
"""

from __future__ import annotations

import logging

from fastapi import Request

from app.config import Settings, get_settings
from app.providers.base import LLMConfigurationError, LLMProvider
from app.providers.openai_compatible import OpenAICompatibleProvider
from app.services.humanizer import HumanizerService

logger = logging.getLogger(__name__)


def build_provider(settings: Settings) -> LLMProvider | None:
    """Create the configured provider, or None when credentials are absent."""

    if not settings.llm_configured:
        logger.warning(
            "LLM provider is not configured; /api/v1 endpoints will return 503 "
            "until LLM_API_KEY, LLM_BASE_URL and LLM_MODEL are set."
        )
        return None

    return OpenAICompatibleProvider(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        timeout=settings.llm_timeout_seconds,
        max_output_tokens=settings.llm_max_output_tokens,
        max_tokens_param=settings.llm_max_tokens_param,
    )


def get_humanizer_service(request: Request) -> HumanizerService:
    provider: LLMProvider | None = getattr(request.app.state, "provider", None)
    if provider is None:
        raise LLMConfigurationError("LLM provider is not configured")
    return HumanizerService(provider)


def get_app_settings() -> Settings:
    return get_settings()
