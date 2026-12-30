"""Authentication schemas."""

from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=120)
    age: Optional[int] = Field(default=None, ge=13, le=120)
    age_range: Optional[str] = Field(default=None, max_length=50)
    height_cm: Optional[float] = Field(default=None, ge=90, le=260)
    weight_kg: Optional[float] = Field(default=None, ge=25, le=350)
    sex: Optional[Literal["male", "female", "other"]] = None
    activity_level: Optional[Literal["sedentary", "light", "moderate", "active", "very_active"]] = "moderate"
    goal_weight_kg: Optional[float] = Field(default=None, ge=25, le=350)
    target_date: Optional[date] = None
    dietary_preferences: List[str] = Field(default_factory=list)
    food_allergies: List[str] = Field(default_factory=list)
    dietary_restrictions: List[str] = Field(default_factory=list)
    fitness_interests: List[str] = Field(default_factory=list)
    favourite_activities: List[str] = Field(default_factory=list)
    wellness_goals: List[str] = Field(default_factory=list)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=255)
    new_password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    onboarding_completed: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
