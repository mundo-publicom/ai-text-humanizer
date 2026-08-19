"""Provider failures surface as safe, user-friendly API errors."""

from app.providers.base import (
    LLMInvalidResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUnavailableError,
)
from tests.conftest import FakeProvider


def test_provider_unavailable_returns_503(make_client, humanize_payload):
    client = make_client(FakeProvider([LLMUnavailableError("upstream down")]))
    response = client.post("/api/v1/humanize", json=humanize_payload("Some text."))

    assert response.status_code == 503
    body = response.json()
    assert body["success"] is False
    assert body["error"]
    # Internal detail must not reach the client.
    assert "upstream down" not in str(body)


def test_provider_timeout_returns_504(make_client, humanize_payload):
    client = make_client(FakeProvider([LLMTimeoutError("timed out")]))
    response = client.post("/api/v1/humanize", json=humanize_payload("Some text."))
    assert response.status_code == 504


def test_rate_limit_returns_429(make_client, humanize_payload):
    client = make_client(FakeProvider([LLMRateLimitError("slow down")]))
    response = client.post("/api/v1/humanize", json=humanize_payload("Some text."))
    assert response.status_code == 429


def test_invalid_provider_response_returns_502(make_client, humanize_payload):
    client = make_client(FakeProvider([LLMInvalidResponseError("garbage")]))
    response = client.post("/api/v1/humanize", json=humanize_payload("Some text."))
    assert response.status_code == 502
    assert response.json()["success"] is False


def test_empty_completion_is_treated_as_an_invalid_response(make_client, humanize_payload):
    client = make_client(FakeProvider(["   \n  "]))
    response = client.post("/api/v1/humanize", json=humanize_payload("Some text."))
    assert response.status_code == 502


def test_missing_configuration_returns_503(humanize_payload, monkeypatch):
    # No dependency override: the app boots without provider credentials, so it
    # must answer 503 rather than attempting a call.
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import create_app

    monkeypatch.setenv("LLM_API_KEY", "")
    get_settings.cache_clear()

    with TestClient(create_app()) as client:
        response = client.post("/api/v1/humanize", json=humanize_payload("Some text."))
        assert response.status_code == 503
        assert response.json()["success"] is False


def test_truncated_completion_returns_a_clear_502(make_client, humanize_payload):
    from app.providers.base import LLMTruncatedError

    client = make_client(FakeProvider([LLMTruncatedError("hit the cap")]))
    response = client.post("/api/v1/humanize", json=humanize_payload("Some text."))

    assert response.status_code == 502
    assert "cut off" in response.json()["error"]
