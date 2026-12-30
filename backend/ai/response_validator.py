"""Validates and sanitizes structured AI responses before any database write."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, ValidationError


class ExtractedFoodItem(BaseModel):
    meal_type: Literal["breakfast", "lunch", "dinner", "snack", "beverage"] = "lunch"
    food_name: str = Field(min_length=1, max_length=200)
    matched_food_key: Optional[str] = Field(default=None, max_length=120)
    quantity: float = Field(default=1.0, gt=0, le=30)
    serving_unit: Optional[str] = Field(default=None, max_length=64)


class ExtractedActivityItem(BaseModel):
    activity_type: Literal["walking", "running", "cycling", "gym", "sports", "other"] = "other"
    activity_name: str = Field(min_length=1, max_length=160)
    duration_minutes: int = Field(gt=0, le=720)
    intensity: Literal["light", "moderate", "vigorous"] = "moderate"


class ExtractedHydrationItem(BaseModel):
    amount_ml: int = Field(gt=0, le=3000)
    beverage_type: str = Field(default="water", min_length=1, max_length=64)


class ExtractedSleepItem(BaseModel):
    duration_hours: float = Field(gt=0, le=24)
    quality: Literal["poor", "fair", "good", "excellent"] = "good"


class ValidatedAIActions(BaseModel):
    reply: str = Field(min_length=1, max_length=4000)
    food_logs: List[ExtractedFoodItem] = Field(default_factory=list)
    activity_logs: List[ExtractedActivityItem] = Field(default_factory=list)
    hydration_logs: List[ExtractedHydrationItem] = Field(default_factory=list)
    sleep_logs: List[ExtractedSleepItem] = Field(default_factory=list)
    profile_updates: Dict[str, Any] = Field(default_factory=dict)
    onboarding_completed: bool = False


ALLOWED_PROFILE_FIELDS = {
    "typical_breakfast",
    "typical_lunch",
    "typical_dinner",
    "water_habit",
    "sleep_schedule",
}


def validate_ai_payload(raw_text: str, structured_data: Optional[Dict[str, Any]]) -> ValidatedAIActions:
    """Validate structured AI output; safely discard invalid fields without crashing."""
    if not isinstance(structured_data, dict):
        return ValidatedAIActions(reply=raw_text.strip() or "I'm here to help with your wellness!")

    reply = str(structured_data.get("reply") or raw_text or "I'm here to help with your wellness!").strip()

    valid_foods: List[ExtractedFoodItem] = []
    for item in structured_data.get("food_logs") or []:
        if isinstance(item, dict):
            try:
                valid_foods.append(ExtractedFoodItem(**item))
            except ValidationError:
                continue

    valid_activities: List[ExtractedActivityItem] = []
    for item in structured_data.get("activity_logs") or []:
        if isinstance(item, dict):
            try:
                valid_activities.append(ExtractedActivityItem(**item))
            except ValidationError:
                continue

    valid_hydration: List[ExtractedHydrationItem] = []
    for item in structured_data.get("hydration_logs") or []:
        if isinstance(item, dict):
            try:
                valid_hydration.append(ExtractedHydrationItem(**item))
            except ValidationError:
                continue

    valid_sleep: List[ExtractedSleepItem] = []
    for item in structured_data.get("sleep_logs") or []:
        if isinstance(item, dict):
            try:
                valid_sleep.append(ExtractedSleepItem(**item))
            except ValidationError:
                continue

    raw_profile = structured_data.get("profile_updates") or {}
    clean_profile: Dict[str, Any] = {}
    if isinstance(raw_profile, dict):
        for k, v in raw_profile.items():
            if k in ALLOWED_PROFILE_FIELDS and isinstance(v, str) and v.strip():
                clean_profile[k] = v.strip()[:255]

    onboarding_completed = bool(structured_data.get("onboarding_completed", False))

    return ValidatedAIActions(
        reply=reply[:4000],
        food_logs=valid_foods,
        activity_logs=valid_activities,
        hydration_logs=valid_hydration,
        sleep_logs=valid_sleep,
        profile_updates=clean_profile,
        onboarding_completed=onboarding_completed,
    )
