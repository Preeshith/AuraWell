"""Tests for replaceable AI provider layer, invalid AI payloads, fallback, and chat logging."""

import pytest

from backend.ai.ai_service import get_ai_provider, list_provider_statuses, process_chat_message
from backend.ai.providers.base_provider import AIProviderUnavailableError, BaseAIProvider
from backend.ai.providers.gemini_provider import GeminiProvider
from backend.ai.providers.mock_provider import MockAIProvider
from backend.ai.response_validator import validate_ai_payload
from backend.config import Settings


class FailingProvider(BaseAIProvider):
    provider_name = "failing_test"

    def is_configured(self) -> bool:
        return True

    async def generate(self, system_prompt, messages, json_mode=False):
        raise AIProviderUnavailableError("Simulated upstream outage")


def test_provider_switching_and_availability():
    mock_cfg = Settings(AI_PROVIDER="mock")
    assert isinstance(get_ai_provider(settings=mock_cfg), MockAIProvider)

    gem_cfg = Settings(AI_PROVIDER="gemini", GEMINI_API_KEY="test-key")
    gem = get_ai_provider(settings=gem_cfg)
    assert isinstance(gem, GeminiProvider)
    assert gem.is_configured() is True

    unconf_cfg = Settings(AI_PROVIDER="gemini", GEMINI_API_KEY="")
    statuses = list_provider_statuses(unconf_cfg)
    gem_status = next(s for s in statuses if s["provider"] == "gemini")
    assert gem_status["configured"] is False
    assert "unavailable" in gem_status["status"]


def test_invalid_ai_response_validation():
    # Out-of-bounds duration, invalid meal_type, disallowed profile field must be safely stripped
    validated = validate_ai_payload(
        "Hello!",
        {
            "reply": "Logged your items.",
            "food_logs": [
                {"meal_type": "breakfast", "food_name": "idli", "quantity": 2},
                {"meal_type": "invalid_meal", "food_name": "bad", "quantity": -5},
            ],
            "activity_logs": [
                {"activity_type": "sports", "activity_name": "Badminton", "duration_minutes": 45},
                {"activity_type": "sports", "activity_name": "Bad", "duration_minutes": 99999},
            ],
            "profile_updates": {"typical_breakfast": "Idli", "hashed_password": "hack"},
        },
    )
    assert len(validated.food_logs) == 1
    assert len(validated.activity_logs) == 1
    assert validated.profile_updates == {"typical_breakfast": "Idli"}


def test_chat_natural_language_logging_and_persistence(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "chat@example.com", "password": "Password123", "name": "Chat User"},
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Log food via natural language
    r1 = client.post(
        "/api/chat/message",
        headers=headers,
        json={"message": "I had two idlis and sambar for breakfast"},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["provider_used"] == "mock"
    assert len(d1["actions_applied"]) >= 2

    # Log activity via natural language
    r2 = client.post(
        "/api/chat/message",
        headers=headers,
        json={"message": "I played badminton for 45 minutes", "conversation_id": d1["conversation"]["id"]},
    )
    assert r2.status_code == 200
    assert any(a["type"] == "activity_log" for a in r2.json()["actions_applied"])

    # Verify records actually persisted to food & activity endpoints
    foods = client.get("/api/foods", headers=headers).json()
    acts = client.get("/api/activities", headers=headers).json()
    assert any("idli" in f["food_name"].lower() for f in foods)
    assert any(a["activity_name"] == "Badminton" and a["duration_minutes"] == 45 for a in acts)

    # Medical safety check
    r3 = client.post(
        "/api/chat/message",
        headers=headers,
        json={"message": "Can you diagnose my chest pain and prescribe medication?"},
    )
    assert r3.status_code == 200
    assert "cannot diagnose medical conditions" in r3.json()["assistant_message"]["content"].lower()


@pytest.mark.anyio
async def test_graceful_fallback_when_provider_fails(client):
    from backend.db.session import get_db
    from backend.main import app
    from backend.models.models import ChatConversation, User

    reg = client.post(
        "/api/auth/register",
        json={"email": "fallback@example.com", "password": "Password123", "name": "Fallback User"},
    ).json()

    db_gen = app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        user = db.query(User).filter(User.id == reg["user"]["id"]).first()
        convo = db.query(ChatConversation).filter(ChatConversation.user_id == user.id).first()
        _um, am, provider_used, fallback_used, _actions = await process_chat_message(
            db=db,
            user=user,
            conversation=convo,
            user_text="I walked for 20 minutes",
            provider_override=FailingProvider(),
        )
        assert fallback_used is True
        assert provider_used == "mock"
        assert "Walking" in am.content or "logged" in am.content.lower()
    finally:
        db.close()


def test_voice_transcribe_endpoint_auth_and_graceful_fallback(client):
    assert client.post("/api/chat/transcribe", json={"audio_base64": "dGVzdA=="}).status_code == 401

    reg = client.post(
        "/api/auth/register",
        json={"email": "voice@example.com", "password": "Password123", "name": "Voice User"},
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    resp = client.post(
        "/api/chat/transcribe",
        headers=headers,
        json={"audio_base64": "dGVzdC1hdWRpby1kYXRhLWZvci1mYWxsYmFjaw==", "mime_type": "audio/webm", "lang": "en-IN"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["available"] is False
    assert body["transcript"] == ""
    assert "detail" in body and len(body["detail"]) > 0
