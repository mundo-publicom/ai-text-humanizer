"""Shared test fixtures: an in-process app wired to a scripted fake provider."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.dependencies import get_humanizer_service
from app.main import create_app
from app.providers.base import LLMProvider
from app.services.humanizer import HumanizerService


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch):
    """Keep the developer's real credentials out of the test run.

    `Settings` reads a `.env` file for local development, so without this the
    suite would pick up a real `LLM_API_KEY` and any test that builds the app
    without overriding the provider would issue real, billable API calls.
    Environment variables take precedence over the `.env` file, so setting them
    here pins the configuration regardless of what is on disk.
    """

    monkeypatch.setenv("LLM_API_KEY", "test-key-not-real")
    monkeypatch.setenv("LLM_BASE_URL", "https://llm.invalid/v1")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


class FakeProvider(LLMProvider):
    """Returns canned responses (or raises canned errors) in order."""

    def __init__(self, responses: list[str | Exception]) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, object]] = []

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
    ) -> str:
        self.calls.append(
            {
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "temperature": temperature,
            }
        )
        if not self._responses:
            raise AssertionError("FakeProvider ran out of scripted responses")
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def make_client():
    """Build a TestClient whose humanizer is backed by the given fake provider."""

    clients: list[TestClient] = []

    def _make(provider: FakeProvider) -> TestClient:
        app = create_app()
        app.dependency_overrides[get_humanizer_service] = lambda: HumanizerService(provider)
        client = TestClient(app)
        clients.append(client)
        return client

    yield _make

    for client in clients:
        client.close()


@pytest.fixture
def humanize_payload():
    def _payload(text: str, **overrides) -> dict:
        payload = {
            "text": text,
            "tone": "natural",
            "strength": 3,
            "sentence_length": "balanced",
            "vocabulary": "normal",
            "preserve": {
                "names": True,
                "numbers": True,
                "dates": True,
                "urls": True,
                "technical_terms": True,
                "code_blocks": True,
            },
            "remove": {
                "filler": True,
                "repetition": True,
                "corporate_jargon": True,
                "excessive_transitions": True,
                "unnecessary_conclusions": True,
            },
        }
        payload.update(overrides)
        return payload

    return _payload
