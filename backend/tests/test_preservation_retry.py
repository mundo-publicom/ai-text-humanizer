"""Retry-once-then-warn behaviour when protected values go missing."""

from app.services.humanizer import PRESERVATION_WARNING
from tests.conftest import FakeProvider

TEXT = "We shipped version 2.5.3 and the docs are at https://example.com/docs."


def test_first_attempt_that_drops_values_triggers_a_retry(make_client, humanize_payload):
    provider = FakeProvider(
        [
            "We shipped a new version and published the docs online.",
            "We shipped version 2.5.3; the docs are at https://example.com/docs.",
        ]
    )
    client = make_client(provider)

    response = client.post("/api/v1/humanize", json=humanize_payload(TEXT))
    body = response.json()

    assert len(provider.calls) == 2
    assert body["warning"] is None
    assert body["missing_protected_values"] == []
    # The retry prompt must call out what was lost.
    retry_prompt = provider.calls[1]["user_prompt"]
    assert "IMPORTANT" in retry_prompt
    assert "2.5.3" in retry_prompt


def test_second_failure_returns_the_text_with_a_warning(make_client, humanize_payload):
    provider = FakeProvider(
        [
            "We shipped a new version and published the docs online.",
            "We shipped a new release and published the docs online.",
        ]
    )
    client = make_client(provider)

    response = client.post("/api/v1/humanize", json=humanize_payload(TEXT))
    assert response.status_code == 200

    body = response.json()
    assert body["success"] is True
    assert body["humanized"]
    assert body["warning"] == PRESERVATION_WARNING
    assert set(body["missing_protected_values"]) == {"2.5.3", "https://example.com/docs"}


def test_disabled_preservation_categories_are_not_validated(make_client, humanize_payload):
    provider = FakeProvider(["We shipped a new version and published the docs online."])
    client = make_client(provider)

    response = client.post(
        "/api/v1/humanize",
        json=humanize_payload(
            TEXT,
            preserve={
                "names": False,
                "numbers": False,
                "dates": False,
                "urls": False,
                "technical_terms": False,
                "code_blocks": False,
            },
        ),
    )

    assert len(provider.calls) == 1
    assert response.json()["warning"] is None


def test_retry_keeps_the_better_attempt(make_client, humanize_payload):
    # First attempt keeps the version, retry loses everything: keep attempt one.
    provider = FakeProvider(
        [
            "We shipped version 2.5.3 and published the docs online.",
            "We shipped a new release and published the docs online.",
        ]
    )
    client = make_client(provider)

    body = client.post("/api/v1/humanize", json=humanize_payload(TEXT)).json()
    assert "2.5.3" in body["humanized"]
    assert body["missing_protected_values"] == ["https://example.com/docs"]
