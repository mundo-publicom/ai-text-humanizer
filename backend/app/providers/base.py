"""Provider-agnostic LLM interface and the error types callers can rely on."""

from abc import ABC, abstractmethod


class LLMError(Exception):
    """Base class for every recoverable provider failure."""

    user_message = "We couldn't process the text. Please try again."
    status_code = 502


class LLMConfigurationError(LLMError):
    user_message = "The text service is not configured yet. Please contact the administrator."
    status_code = 503


class LLMTimeoutError(LLMError):
    user_message = "The request took too long. Please try again with shorter text."
    status_code = 504


class LLMUnavailableError(LLMError):
    user_message = "The text service is temporarily unavailable. Please try again shortly."
    status_code = 503


class LLMRateLimitError(LLMError):
    user_message = "Too many requests right now. Please wait a moment and try again."
    status_code = 429


class LLMInvalidResponseError(LLMError):
    user_message = "We couldn't process the text. Please try again."
    status_code = 502


class LLMTruncatedError(LLMError):
    """The model hit its output cap before finishing the rewrite."""

    user_message = (
        "The rewrite was cut off before it finished. Please try again with shorter text."
    )
    status_code = 502


class LLMProvider(ABC):
    """Minimal contract every provider implementation must satisfy."""

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
    ) -> str:
        """Return the model's completion for the given prompts."""

    async def aclose(self) -> None:
        """Release any long-lived resources. Optional for implementations."""
