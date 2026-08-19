"""Input validation and health endpoint behaviour."""

from app.models.requests import MAX_TEXT_LENGTH
from tests.conftest import FakeProvider


def test_health_reports_ok(make_client):
    client = make_client(FakeProvider([]))
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    # The health payload must never carry credentials or provider details.
    assert set(body) == {"status", "llm_configured"}


def test_empty_text_is_rejected(make_client, humanize_payload):
    client = make_client(FakeProvider(["should not be called"]))
    response = client.post("/api/v1/humanize", json=humanize_payload(""))
    assert response.status_code == 422
    assert response.json()["success"] is False


def test_whitespace_only_text_is_rejected(make_client, humanize_payload):
    client = make_client(FakeProvider(["should not be called"]))
    response = client.post("/api/v1/humanize", json=humanize_payload("   \n\t  "))
    assert response.status_code == 422


def test_text_at_maximum_length_is_accepted(make_client, humanize_payload):
    text = "word " * (MAX_TEXT_LENGTH // 5)
    text = text[:MAX_TEXT_LENGTH]
    assert len(text) == MAX_TEXT_LENGTH

    client = make_client(FakeProvider(["rewritten text"]))
    response = client.post("/api/v1/humanize", json=humanize_payload(text))
    assert response.status_code == 200


def test_text_over_maximum_length_is_rejected(make_client, humanize_payload):
    client = make_client(FakeProvider(["should not be called"]))
    response = client.post("/api/v1/humanize", json=humanize_payload("a" * (MAX_TEXT_LENGTH + 1)))
    assert response.status_code == 422
    assert "detail" in response.json()


def test_out_of_range_strength_is_rejected(make_client, humanize_payload):
    client = make_client(FakeProvider(["should not be called"]))
    response = client.post("/api/v1/humanize", json=humanize_payload("Hello.", strength=9))
    assert response.status_code == 422


def test_unknown_tone_is_rejected(make_client, humanize_payload):
    client = make_client(FakeProvider(["should not be called"]))
    response = client.post("/api/v1/humanize", json=humanize_payload("Hello.", tone="pirate"))
    assert response.status_code == 422


def test_unknown_refine_action_is_rejected(make_client):
    client = make_client(FakeProvider(["should not be called"]))
    response = client.post("/api/v1/refine", json={"text": "Hello.", "action": "translate"})
    assert response.status_code == 422
