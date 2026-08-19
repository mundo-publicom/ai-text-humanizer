"""Response models for the public API."""

from pydantic import BaseModel


class TextStats(BaseModel):
    original_words: int
    humanized_words: int
    word_difference: int


class HumanizeResponse(BaseModel):
    success: bool = True
    original: str
    humanized: str
    stats: TextStats
    # Present when the rewrite dropped values the user asked to preserve.
    warning: str | None = None
    missing_protected_values: list[str] = []


class HealthResponse(BaseModel):
    status: str
    llm_configured: bool


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: str | None = None
