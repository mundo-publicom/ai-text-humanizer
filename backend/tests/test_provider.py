"""OpenAI-compatible provider: happy path and every failure mode we handle."""

import json

import httpx
import pytest

from app.providers.base import (
    LLMConfigurationError,
    LLMInvalidResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMTruncatedError,
    LLMUnavailableError,
)
from app.providers.openai_compatible import OpenAICompatibleProvider

BASE_URL = "https://llm.example.com/v1"


def _provider(handler) -> OpenAICompatibleProvider:
    transport = httpx.MockTransport(handler)
    return OpenAICompatibleProvider(
        api_key="test-key",
        base_url=BASE_URL,
        model="test-model",
        client=httpx.AsyncClient(transport=transport),
    )


async def test_generate_returns_the_message_content():
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        return httpx.Response(200, json={"choices": [{"message": {"content": " Rewritten. "}}]})

    provider = _provider(handler)
    result = await provider.generate("system", "user", temperature=0.5)

    assert result == "Rewritten."
    assert captured["url"] == f"{BASE_URL}/chat/completions"
    assert captured["auth"] == "Bearer test-key"


async def test_generate_supports_structured_content_parts():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": [{"type": "text", "text": "Rewritten."}]}}]},
        )

    assert await _provider(handler).generate("system", "user") == "Rewritten."


async def test_missing_configuration_is_rejected_at_construction():
    with pytest.raises(LLMConfigurationError):
        OpenAICompatibleProvider(api_key="", base_url=BASE_URL, model="test-model")


async def test_timeout_is_mapped_to_a_timeout_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("too slow", request=request)

    with pytest.raises(LLMTimeoutError):
        await _provider(handler).generate("system", "user")


async def test_network_failure_is_mapped_to_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    with pytest.raises(LLMUnavailableError):
        await _provider(handler).generate("system", "user")


async def test_rate_limit_is_mapped_to_a_rate_limit_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": "slow down"})

    with pytest.raises(LLMRateLimitError):
        await _provider(handler).generate("system", "user")


async def test_bad_credentials_are_mapped_to_a_configuration_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid api key"})

    with pytest.raises(LLMConfigurationError):
        await _provider(handler).generate("system", "user")


async def test_server_error_is_mapped_to_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="upstream exploded")

    with pytest.raises(LLMUnavailableError):
        await _provider(handler).generate("system", "user")


async def test_non_json_body_is_an_invalid_response():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>not json</html>")

    with pytest.raises(LLMInvalidResponseError):
        await _provider(handler).generate("system", "user")


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"choices": []},
        {"choices": [{}]},
        {"choices": [{"message": {}}]},
        {"choices": [{"message": {"content": ""}}]},
        {"choices": [{"message": {"content": 42}}]},
    ],
)
async def test_malformed_payloads_are_invalid_responses(payload):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    with pytest.raises(LLMInvalidResponseError):
        await _provider(handler).generate("system", "user")


def _unsupported_parameter(param: str, message: str) -> dict:
    """The exact error shape OpenAI returns for a rejected parameter."""
    return {
        "error": {
            "message": message,
            "type": "invalid_request_error",
            "param": param,
            "code": "unsupported_parameter",
        }
    }


async def test_max_tokens_is_renamed_when_the_model_rejects_it():
    """Reproduces the newer-OpenAI-model failure: 'Use max_completion_tokens instead'."""
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        seen.append(payload)
        if "max_tokens" in payload:
            return httpx.Response(
                400,
                json=_unsupported_parameter(
                    "max_tokens",
                    "Unsupported parameter: 'max_tokens' is not supported with this "
                    "model. Use 'max_completion_tokens' instead.",
                ),
            )
        return httpx.Response(200, json={"choices": [{"message": {"content": "Rewritten."}}]})

    provider = _provider(handler)
    assert await provider.generate("system", "user") == "Rewritten."

    assert len(seen) == 2
    assert "max_tokens" in seen[0]
    assert seen[1]["max_completion_tokens"] == 8192
    assert "max_tokens" not in seen[1]


async def test_the_renamed_parameter_is_remembered_for_later_requests():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        seen.append(payload)
        if "max_tokens" in payload:
            return httpx.Response(
                400, json=_unsupported_parameter("max_tokens", "Use 'max_completion_tokens'.")
            )
        return httpx.Response(200, json={"choices": [{"message": {"content": "Rewritten."}}]})

    provider = _provider(handler)
    await provider.generate("system", "user")
    await provider.generate("system", "user")

    # First call probes and retries; the second goes straight to the new name.
    assert len(seen) == 3
    assert "max_completion_tokens" in seen[2]


async def test_temperature_is_dropped_when_the_model_rejects_it():
    """Reasoning models only accept their default sampling temperature."""
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        seen.append(payload)
        if "temperature" in payload:
            return httpx.Response(
                400,
                json=_unsupported_parameter(
                    "temperature", "Unsupported value: 'temperature' does not support 0.6."
                ),
            )
        return httpx.Response(200, json={"choices": [{"message": {"content": "Rewritten."}}]})

    provider = _provider(handler)
    assert await provider.generate("system", "user", temperature=0.6) == "Rewritten."
    assert "temperature" in seen[0]
    assert "temperature" not in seen[1]


async def test_both_parameters_can_be_negotiated_in_one_call():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        seen.append(payload)
        if "max_tokens" in payload:
            return httpx.Response(
                400, json=_unsupported_parameter("max_tokens", "Use 'max_completion_tokens'.")
            )
        if "temperature" in payload:
            return httpx.Response(
                400, json=_unsupported_parameter("temperature", "Only the default is supported.")
            )
        return httpx.Response(200, json={"choices": [{"message": {"content": "Rewritten."}}]})

    provider = _provider(handler)
    assert await provider.generate("system", "user") == "Rewritten."
    assert "max_completion_tokens" in seen[-1]
    assert "temperature" not in seen[-1]


async def test_the_token_parameter_can_be_pinned_by_configuration():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Rewritten."}}]})

    provider = OpenAICompatibleProvider(
        api_key="test-key",
        base_url=BASE_URL,
        model="test-model",
        max_tokens_param="max_completion_tokens",
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    await provider.generate("system", "user")

    # Pinned: no probe request with the old name.
    assert len(seen) == 1
    assert "max_completion_tokens" in seen[0]


async def test_a_bad_request_we_cannot_adapt_is_a_configuration_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "message": "The model 'nope' does not exist.",
                    "type": "invalid_request_error",
                    "param": None,
                    "code": "model_not_found",
                }
            },
        )

    # Retrying an identical request will not help, so this must not be reported
    # as a transient outage.
    with pytest.raises(LLMConfigurationError):
        await _provider(handler).generate("system", "user")


async def test_negotiation_gives_up_instead_of_looping():
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        # Always blames whichever token parameter was sent, so each retry flips
        # the name back and forth.
        payload = json.loads(request.content)
        param = "max_tokens" if "max_tokens" in payload else "max_completion_tokens"
        return httpx.Response(400, json=_unsupported_parameter(param, "nope"))

    with pytest.raises(LLMConfigurationError):
        await _provider(handler).generate("system", "user")
    assert len(calls) <= 3


async def test_a_truncated_completion_is_reported_as_truncation():
    """Reasoning models spend the output cap on hidden reasoning tokens."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": ""}, "finish_reason": "length"}],
                "usage": {"completion_tokens_details": {"reasoning_tokens": 8192}},
            },
        )

    with pytest.raises(LLMTruncatedError):
        await _provider(handler).generate("system", "user")


async def test_a_complete_completion_is_not_flagged_as_truncated():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Rewritten."}, "finish_reason": "stop"}]},
        )

    assert await _provider(handler).generate("system", "user") == "Rewritten."
