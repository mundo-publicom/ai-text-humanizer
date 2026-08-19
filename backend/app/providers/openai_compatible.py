"""Provider for any service exposing an OpenAI-style /chat/completions API.

Not every OpenAI-compatible endpoint accepts the same request body. Newer
OpenAI models replaced `max_tokens` with `max_completion_tokens`, and the
reasoning models reject a custom `temperature` outright. Rather than pinning the
app to one model family, the provider negotiates: when the API rejects a
parameter it names in `error.param`, the provider adapts and retries, then
remembers the adaptation so later requests pay the cost only once.
"""

from __future__ import annotations

import logging
from typing import Any, Literal

import httpx

from app.providers.base import (
    LLMConfigurationError,
    LLMInvalidResponseError,
    LLMProvider,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMTruncatedError,
    LLMUnavailableError,
)

logger = logging.getLogger(__name__)

MaxTokensParam = Literal["auto", "max_tokens", "max_completion_tokens"]

# Error codes the API uses when a parameter is valid JSON but not accepted for
# the requested model.
_PARAMETER_REJECTED_CODES = frozenset(
    {"unsupported_parameter", "unsupported_value", "invalid_parameter"}
)

# How many times a single generate() call may adapt its payload and retry.
# Two is enough to drop `temperature` and rename `max_tokens` in one call.
_MAX_NEGOTIATION_ATTEMPTS = 3


class OpenAICompatibleProvider(LLMProvider):
    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 90.0,
        max_output_tokens: int = 8192,
        max_tokens_param: MaxTokensParam = "auto",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not api_key or not base_url or not model:
            raise LLMConfigurationError("LLM_API_KEY, LLM_BASE_URL and LLM_MODEL must all be set")

        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._max_output_tokens = max_output_tokens
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=httpx.Timeout(timeout))

        # Negotiated state, shared across requests for the process lifetime.
        self._token_param: str = (
            "max_tokens" if max_tokens_param == "auto" else max_tokens_param
        )
        self._send_temperature = True

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
    ) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        for _ in range(_MAX_NEGOTIATION_ATTEMPTS):
            response = await self._post(self._build_payload(messages, temperature))

            if response.status_code == 400 and self._adapt_to(response):
                continue

            return self._read_completion(response)

        raise LLMConfigurationError(
            "provider rejected the request body after adapting the known parameters"
        )

    def _build_payload(self, messages: list[dict[str, str]], temperature: float) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            self._token_param: self._max_output_tokens,
        }
        if self._send_temperature:
            payload["temperature"] = temperature
        return payload

    async def _post(self, payload: dict[str, Any]) -> httpx.Response:
        try:
            return await self._client.post(
                f"{self._base_url}/chat/completions",
                json=payload,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
            )
        except httpx.TimeoutException as exc:
            logger.warning("LLM request timed out: %s", exc)
            raise LLMTimeoutError("provider timeout") from exc
        except httpx.HTTPError as exc:
            logger.warning("LLM request failed at the network layer: %s", exc)
            raise LLMUnavailableError("provider network failure") from exc

    def _adapt_to(self, response: httpx.Response) -> bool:
        """Adjust the payload shape for a rejected parameter.

        Returns True when something changed and the request is worth retrying.
        """

        error = self._error_object(response)
        code = error.get("code")
        param = error.get("param")

        if code not in _PARAMETER_REJECTED_CODES or not isinstance(param, str):
            return False

        if param == "max_tokens" and self._token_param == "max_tokens":
            # Newer OpenAI models renamed this parameter; o-series rejects the
            # old name entirely.
            logger.info(
                "Model %s rejects 'max_tokens'; switching to 'max_completion_tokens'",
                self._model,
            )
            self._token_param = "max_completion_tokens"
            return True

        if param == "max_completion_tokens" and self._token_param == "max_completion_tokens":
            # Older or third-party endpoints only know the original name.
            logger.info(
                "Model %s rejects 'max_completion_tokens'; falling back to 'max_tokens'",
                self._model,
            )
            self._token_param = "max_tokens"
            return True

        if param == "temperature" and self._send_temperature:
            # Reasoning models only accept their default sampling temperature.
            logger.info(
                "Model %s rejects a custom 'temperature'; omitting it from now on",
                self._model,
            )
            self._send_temperature = False
            return True

        return False

    @staticmethod
    def _error_object(response: httpx.Response) -> dict[str, Any]:
        try:
            body = response.json()
        except ValueError:
            return {}
        error = body.get("error") if isinstance(body, dict) else None
        return error if isinstance(error, dict) else {}

    def _read_completion(self, response: httpx.Response) -> str:
        if response.status_code == 429:
            logger.warning("LLM provider rate limited the request")
            raise LLMRateLimitError("provider rate limit")

        if response.status_code >= 400:
            # The body may echo request content; log a bounded excerpt only.
            logger.warning(
                "LLM provider returned HTTP %s: %s",
                response.status_code,
                response.text[:500],
            )
            if response.status_code in (401, 403):
                raise LLMConfigurationError("provider rejected the credentials")
            if response.status_code in (400, 404, 422):
                # The request or the configured model is wrong, and retrying an
                # identical request will not help. Surface it as configuration.
                raise LLMConfigurationError(
                    f"provider rejected the request with HTTP {response.status_code}"
                )
            raise LLMUnavailableError(f"provider returned HTTP {response.status_code}")

        try:
            data = response.json()
        except ValueError as exc:
            logger.warning("LLM provider returned a non-JSON body")
            raise LLMInvalidResponseError("provider returned invalid JSON") from exc

        content = self._extract_content(data)
        finish_reason = self._finish_reason(data)

        if finish_reason == "length":
            # Reasoning models bill their hidden reasoning against the same cap,
            # so a generous-looking budget can be consumed before any visible
            # text is produced.
            logger.warning(
                "Model %s hit the %s cap of %d before finishing; raise "
                "LLM_MAX_OUTPUT_TOKENS or send shorter text",
                self._model,
                self._token_param,
                self._max_output_tokens,
            )
            raise LLMTruncatedError("provider stopped at the output token cap")

        if not content.strip():
            raise LLMInvalidResponseError("provider returned an empty completion")
        return content.strip()

    @staticmethod
    def _finish_reason(data: dict[str, Any]) -> str | None:
        choices = data.get("choices")
        if isinstance(choices, list) and choices and isinstance(choices[0], dict):
            reason = choices[0].get("finish_reason")
            if isinstance(reason, str):
                return reason
        return None

    @staticmethod
    def _extract_content(data: object) -> str:
        if not isinstance(data, dict):
            raise LLMInvalidResponseError("provider response was not an object")

        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise LLMInvalidResponseError("provider response had no choices")

        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        if not isinstance(message, dict):
            raise LLMInvalidResponseError("provider response had no message")

        content = message.get("content")
        if isinstance(content, list):
            # Some gateways return content as a list of typed parts.
            content = "".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict) and part.get("type") in (None, "text")
            )
        if not isinstance(content, str):
            raise LLMInvalidResponseError("provider response content was not text")
        return content

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()
