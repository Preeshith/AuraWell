"""AI service orchestrating provider selection, fallback, validation, and safe record persistence."""

import logging
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

logger = logging.getLogger("aurawell.ai")

from backend.ai.prompt_manager import build_system_prompt
from backend.ai.providers.anthropic_provider import AnthropicProvider
from backend.ai.providers.base_provider import AIProviderError, AIResponse, BaseAIProvider
from backend.ai.providers.gemini_provider import GeminiProvider
from backend.ai.providers.mock_provider import MockAIProvider
from backend.ai.providers.openai_provider import OpenAIProvider
from backend.ai.response_validator import validate_ai_payload
from backend.config import Settings, get_settings
from backend.models.models import ChatConversation, ChatMessage, User, UserProfile
from backend.schemas.logs import (
    ActivityLogCreate,
    FoodLogCreate,
    HydrationLogCreate,
    SleepLogCreate,
)
from backend.services.activity_service import create_activity_log
from backend.services.analytics_service import get_dashboard_analytics
from backend.services.food_service import create_food_log
from backend.services.hydration_service import create_hydration_log
from backend.services.sleep_service import create_sleep_log


def get_ai_provider(provider_name: Optional[str] = None, settings: Optional[Settings] = None) -> BaseAIProvider:
    """Factory returning the configured AI provider adapter."""
    cfg = settings or get_settings()
    name = (provider_name or cfg.AI_PROVIDER or "mock").strip().lower()

    if name == "gemini":
        return GeminiProvider(api_key=cfg.GEMINI_API_KEY, model=cfg.AI_MODEL, timeout=cfg.AI_TIMEOUT_SECONDS)
    if name == "openai":
        return OpenAIProvider(api_key=cfg.OPENAI_API_KEY, model=cfg.AI_MODEL, timeout=cfg.AI_TIMEOUT_SECONDS)
    if name == "anthropic":
        return AnthropicProvider(api_key=cfg.ANTHROPIC_API_KEY, model=cfg.AI_MODEL, timeout=cfg.AI_TIMEOUT_SECONDS)
    return MockAIProvider(model=cfg.AI_MODEL)


def list_provider_statuses(settings: Optional[Settings] = None) -> List[Dict[str, Any]]:
    """Report configuration availability for all supported AI providers."""
    cfg = settings or get_settings()
    active = (cfg.AI_PROVIDER or "mock").strip().lower()
    providers = [
        GeminiProvider(api_key=cfg.GEMINI_API_KEY, model=cfg.AI_MODEL),
        OpenAIProvider(api_key=cfg.OPENAI_API_KEY, model=cfg.AI_MODEL),
        AnthropicProvider(api_key=cfg.ANTHROPIC_API_KEY, model=cfg.AI_MODEL),
        MockAIProvider(model=cfg.AI_MODEL),
    ]
    return [
        {
            "provider": p.provider_name,
            "model": p.model,
            "configured": p.is_configured(),
            "active": p.provider_name == active,
            "status": "available" if p.is_configured() else "unavailable (API key not configured)",
        }
        for p in providers
    ]


async def process_chat_message(
    db: Session,
    user: User,
    conversation: ChatConversation,
    user_text: str,
    provider_override: Optional[BaseAIProvider] = None,
) -> Tuple[ChatMessage, ChatMessage, str, bool, List[Dict[str, Any]], Dict[str, Any]]:
    """Handle a chat turn: save user message, call AI with fallback, validate, persist logs, and save reply."""
    user_msg = ChatMessage(
        conversation_id=conversation.id,
        user_id=user.id,
        role="user",
        content=user_text.strip(),
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    analytics = get_dashboard_analytics(db, user.id)
    system_prompt = build_system_prompt(
        profile=profile,
        recent_summary=analytics["summary"],
        is_onboarding=conversation.is_onboarding and not user.onboarding_completed,
    )

    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation.id, ChatMessage.user_id == user.id)
        .order_by(ChatMessage.created_at.asc())
        .limit(16)
        .all()
    )
    formatted_history = [{"role": m.role, "content": m.content} for m in history if m.role in ("user", "assistant")]

    provider = provider_override or get_ai_provider()
    fallback_used = False
    fallback_reason: Optional[str] = None
    ai_response: AIResponse

    if not provider.is_configured():
        fallback_used = True
        fallback_reason = f"Provider '{provider.provider_name}' is not configured (missing API key)."
        logger.warning("AI fallback triggered: %s", fallback_reason)
        mock = MockAIProvider()
        ai_response = await mock.generate(system_prompt, formatted_history, json_mode=True)
    else:
        try:
            ai_response = await provider.generate(system_prompt, formatted_history, json_mode=True)
        except AIProviderError as exc:
            fallback_used = True
            fallback_reason = str(exc)
            logger.error("AI provider '%s' failed, falling back to mock: %s", provider.provider_name, fallback_reason)
            mock = MockAIProvider()
            ai_response = await mock.generate(system_prompt, formatted_history, json_mode=True)

    validated = validate_ai_payload(ai_response.text, ai_response.structured_data)
    actions_applied: List[Dict[str, Any]] = []

    for food_item in validated.food_logs:
        created = create_food_log(
            db,
            user.id,
            FoodLogCreate(
                meal_type=food_item.meal_type,
                food_name=food_item.food_name,
                matched_food_key=food_item.matched_food_key,
                quantity=food_item.quantity,
                serving_unit=food_item.serving_unit,
            ),
            logged_via="ai_chat",
        )
        actions_applied.append({"type": "food_log", "id": created.id, "label": f"{created.quantity:g} {created.serving_unit} {created.food_name}"})

    for act_item in validated.activity_logs:
        created = create_activity_log(
            db,
            user.id,
            ActivityLogCreate(
                activity_type=act_item.activity_type,
                activity_name=act_item.activity_name,
                duration_minutes=act_item.duration_minutes,
                intensity=act_item.intensity,
            ),
            logged_via="ai_chat",
        )
        actions_applied.append({"type": "activity_log", "id": created.id, "label": f"{created.activity_name} ({created.duration_minutes} min)"})

    for hyd_item in validated.hydration_logs:
        created = create_hydration_log(
            db,
            user.id,
            HydrationLogCreate(amount_ml=hyd_item.amount_ml, beverage_type=hyd_item.beverage_type),
        )
        actions_applied.append({"type": "hydration_log", "id": created.id, "label": f"{created.amount_ml} ml {created.beverage_type}"})

    for sleep_item in validated.sleep_logs:
        created = create_sleep_log(
            db,
            user.id,
            SleepLogCreate(duration_hours=sleep_item.duration_hours, quality=sleep_item.quality),
        )
        actions_applied.append({"type": "sleep_log", "id": created.id, "label": f"{created.duration_hours} hrs sleep"})

    if validated.profile_updates and profile:
        for field, val in validated.profile_updates.items():
            setattr(profile, field, val)
        db.commit()

    if validated.onboarding_completed and not user.onboarding_completed:
        user.onboarding_completed = True
        conversation.is_onboarding = False
        db.commit()

    updated_analytics = get_dashboard_analytics(db, user.id)
    calorie_summary = updated_analytics["calorie_tracker"]

    reply_text = validated.reply
    if validated.food_logs:
        reply_text += (
            f"\n\nToday's calories: {calorie_summary['eaten']} kcal eaten · "
            f"{calorie_summary['remaining']} kcal remaining (target {calorie_summary['target']} kcal)."
        )
    

    assistant_msg = ChatMessage(
        conversation_id=conversation.id,
        user_id=user.id,
        role="assistant",
        content=reply_text,
        metadata_json={
            "actions_applied": actions_applied,
            "calorie_summary": calorie_summary,
            "provider": ai_response.provider,
            "fallback_used": fallback_used,
            "fallback_reason": fallback_reason,
        },
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return user_msg, assistant_msg, ai_response.provider, fallback_used, actions_applied, calorie_summary
