"""Food, activity, hydration, sleep, and nutrition schemas."""

from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


MealType = Literal["breakfast", "lunch", "dinner", "snack", "beverage"]
ActivityType = Literal["walking", "running", "cycling", "gym", "sports", "other"]
IntensityType = Literal["light", "moderate", "vigorous"]
SleepQualityType = Literal["poor", "fair", "good", "excellent"]


class FoodLogCreate(BaseModel):
    log_date: Optional[date] = None
    meal_type: MealType
    food_name: str = Field(min_length=1, max_length=200)
    matched_food_key: Optional[str] = Field(default=None, max_length=120)
    quantity: float = Field(default=1.0, gt=0, le=50)
    serving_unit: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = Field(default=None, max_length=500)


class FoodLogUpdate(BaseModel):
    log_date: Optional[date] = None
    meal_type: Optional[MealType] = None
    food_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    matched_food_key: Optional[str] = Field(default=None, max_length=120)
    quantity: Optional[float] = Field(default=None, gt=0, le=50)
    serving_unit: Optional[str] = Field(default=None, max_length=64)
    notes: Optional[str] = Field(default=None, max_length=500)


class FoodLogResponse(BaseModel):
    id: int
    user_id: int
    log_date: date
    meal_type: str
    food_name: str
    matched_food_key: Optional[str]
    quantity: float
    serving_unit: str
    serving_grams: float
    calories_est: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    nutrition_source: str
    uncertainty_note: str
    notes: Optional[str]
    logged_via: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ActivityLogCreate(BaseModel):
    log_date: Optional[date] = None
    activity_type: ActivityType
    activity_name: str = Field(min_length=1, max_length=160)
    duration_minutes: int = Field(gt=0, le=1440)
    intensity: IntensityType = "moderate"
    notes: Optional[str] = Field(default=None, max_length=500)


class ActivityLogUpdate(BaseModel):
    log_date: Optional[date] = None
    activity_type: Optional[ActivityType] = None
    activity_name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    duration_minutes: Optional[int] = Field(default=None, gt=0, le=1440)
    intensity: Optional[IntensityType] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class ActivityLogResponse(BaseModel):
    id: int
    user_id: int
    log_date: date
    activity_type: str
    activity_name: str
    duration_minutes: int
    intensity: str
    notes: Optional[str]
    logged_via: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HydrationLogCreate(BaseModel):
    log_date: Optional[date] = None
    amount_ml: int = Field(gt=0, le=5000)
    beverage_type: str = Field(default="water", min_length=1, max_length=64)


class HydrationLogResponse(BaseModel):
    id: int
    user_id: int
    log_date: date
    amount_ml: int
    beverage_type: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SleepLogCreate(BaseModel):
    log_date: Optional[date] = None
    duration_hours: float = Field(gt=0, le=24)
    quality: SleepQualityType = "good"
    bedtime: Optional[str] = Field(default=None, max_length=32)
    wake_time: Optional[str] = Field(default=None, max_length=32)
    notes: Optional[str] = Field(default=None, max_length=500)


class SleepLogResponse(BaseModel):
    id: int
    user_id: int
    log_date: date
    duration_hours: float
    quality: str
    bedtime: Optional[str]
    wake_time: Optional[str]
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class NutritionItemResponse(BaseModel):
    key: str
    name: str
    category: str
    default_unit: str
    serving_grams: float
    calories_est: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    source: str
    uncertainty_note: str
