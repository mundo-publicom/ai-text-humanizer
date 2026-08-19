"""Application configuration loaded from the environment."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings.

    Values are read from the process environment and, for local development,
    from a `.env` file at the repository root or inside `backend/`.
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM provider (OpenAI-compatible chat-completions API).
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 90.0
    # Caps the completion. Reasoning models count their hidden reasoning
    # tokens against this too, so the default leaves headroom.
    llm_max_output_tokens: int = 16384
    # Which token-cap parameter the model expects. "auto" starts with
    # `max_tokens` and switches to `max_completion_tokens` if the provider
    # rejects it, which is what newer OpenAI models require. Pin it to skip
    # the one-time probe.
    llm_max_tokens_param: Literal["auto", "max_tokens", "max_completion_tokens"] = "auto"

    # CORS: comma-separated list of allowed origins for the browser app.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key and self.llm_base_url and self.llm_model)


@lru_cache
def get_settings() -> Settings:
    return Settings()
