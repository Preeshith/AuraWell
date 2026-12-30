"""User profile and preferences schemas."""

from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    age: Optional[int] = Field(default=None, ge=13, le=120)
    age_range: Optional[str] = Field(default=None, max_length=50)
    height_cm: Optional[float] = Field(default=None, ge=90, le=260)
    weight_kg: Optional[float] = Field(default=None, ge=25, le=350)
    sex: Optional[Literal["male", "female", "other"]] = None
    activity_level: Optional[Literal["sedentary", "light", "moderate", "active", "very_active"]] = None
    goal_weight_kg: Optional[float] = Field(default=None, ge=25, le=350)
    target_date: Optional[date] = None
    dietary_preferences: Optional[List[str]] = None
    food_allergies: Optional[List[str]] = None
    dietary_restrictions: Optional[List[str]] = None
    fitness_interests: Optional[List[str]] = None
    favourite_activities: Optional[List[str]] = None
    wellness_goals: Optional[List[str]] = None
    typical_breakfast: Optional[str] = Field(default=None, max_length=255)
    typical_lunch: Optional[str] = Field(default=None, max_length=255)
    typical_dinner: Optional[str] = Field(default=None, max_length=255)
    favourite_foods: Optional[List[str]] = None
    water_habit: Optional[str] = Field(default=None, max_length=120)
    sleep_schedule: Optional[str] = Field(default=None, max_length=120)


class ProfileResponse(BaseModel):
    id: int
    user_id: int
    name: str
    age: Optional[int] = None
    age_range: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    sex: Optional[str] = None
    activity_level: Optional[str] = "moderate"
    goal_weight_kg: Optional[float] = None
    target_date: Optional[date] = None
    dietary_preferences: List[str] = Field(default_factory=list)
    food_allergies: List[str] = Field(default_factory=list)
    dietary_restrictions: List[str] = Field(default_factory=list)
    fitness_interests: List[str] = Field(default_factory=list)
    favourite_activities: List[str] = Field(default_factory=list)
    wellness_goals: List[str] = Field(default_factory=list)
    typical_breakfast: Optional[str] = None
    typical_lunch: Optional[str] = None
    typical_dinner: Optional[str] = None
    favourite_foods: List[str] = Field(default_factory=list)
    water_habit: Optional[str] = None
    sleep_schedule: Optional[str] = None
    updated_at: datetime

    model_config = {"from_attributes": True}


class PreferencesUpdate(BaseModel):
    theme: Optional[str] = Field(default=None, pattern="^(dark|light)$")
    units: Optional[str] = Field(default=None, pattern="^(metric|imperial)$")
    hydration_goal_ml: Optional[int] = Field(default=None, ge=500, le=6000)
    sleep_goal_hours: Optional[float] = Field(default=None, ge=4.0, le=12.0)
    ai_tone: Optional[str] = Field(default=None, pattern="^(friendly|concise|encouraging)$")
    notifications_enabled: Optional[bool] = None


class PreferencesResponse(BaseModel):
    id: int
    user_id: int
    theme: str
    units: str
    hydration_goal_ml: int
    sleep_goal_hours: float
    ai_tone: str
    notifications_enabled: bool

    model_config = {"from_attributes": True}
