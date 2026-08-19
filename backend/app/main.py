"""FastAPI application entry point."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import health, humanize
from app.config import get_settings
from app.dependencies import build_provider
from app.models.responses import ErrorResponse
from app.providers.base import LLMError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.provider = build_provider(settings)
    try:
        yield
    finally:
        provider = getattr(app.state, "provider", None)
        if provider is not None:
            await provider.aclose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Humanizer API",
        version="1.0.0",
        description="Rewrites AI-assisted drafts so they read naturally while preserving meaning.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    app.include_router(health.router)
    app.include_router(humanize.router)

    @app.exception_handler(LLMError)
    async def handle_llm_error(request: Request, exc: LLMError) -> JSONResponse:
        # The real cause is logged; the client only sees a safe message so no
        # provider hostnames, credentials or payloads can leak.
        logger.error("LLM error on %s: %s: %s", request.url.path, type(exc).__name__, exc)
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(error=exc.user_message).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                error="The request could not be processed. Please check your text and settings.",
                detail=_first_validation_message(exc),
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="We couldn't process the text. Please try again."
            ).model_dump(),
        )

    return app


def _first_validation_message(exc: RequestValidationError) -> str | None:
    errors = exc.errors()
    if not errors:
        return None
    first = errors[0]
    location = ".".join(str(part) for part in first.get("loc", ()) if part != "body")
    message = first.get("msg", "invalid value")
    return f"{location}: {message}" if location else message


app = create_app()
