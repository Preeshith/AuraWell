"""SQLAlchemy ORM models for AuraWell."""

from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from backend.db.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    password_reset_token = Column(String(255), nullable=True)
    password_reset_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    food_logs = relationship("FoodLog", back_populates="user", cascade="all, delete-orphan")
    activity_logs = relationship("ActivityLog", back_populates="user", cascade="all, delete-orphan")
    hydration_logs = relationship("HydrationLog", back_populates="user", cascade="all, delete-orphan")
    sleep_logs = relationship("SleepLog", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("ChatConversation", back_populates="user", cascade="all, delete-orphan")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    age = Column(Integer, nullable=True)
    age_range = Column(String(50), nullable=True)
    height_cm = Column(Float, nullable=True)
    weight_kg = Column(Float, nullable=True)
    sex = Column(String(16), nullable=True)
    activity_level = Column(String(32), default="moderate", nullable=True)
    goal_weight_kg = Column(Float, nullable=True)
    target_date = Column(Date, nullable=True)
    dietary_preferences = Column(JSON, default=list, nullable=False)
    food_allergies = Column(JSON, default=list, nullable=False)
    dietary_restrictions = Column(JSON, default=list, nullable=False)
    fitness_interests = Column(JSON, default=list, nullable=False)
    favourite_activities = Column(JSON, default=list, nullable=False)
    wellness_goals = Column(JSON, default=list, nullable=False)
    typical_breakfast = Column(String(255), nullable=True)
    typical_lunch = Column(String(255), nullable=True)
    typical_dinner = Column(String(255), nullable=True)
    favourite_foods = Column(JSON, default=list, nullable=False)
    water_habit = Column(String(120), nullable=True)
    sleep_schedule = Column(String(120), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    theme = Column(String(32), default="dark", nullable=False)
    units = Column(String(32), default="metric", nullable=False)
    hydration_goal_ml = Column(Integer, default=2500, nullable=False)
    sleep_goal_hours = Column(Float, default=8.0, nullable=False)
    ai_tone = Column(String(32), default="friendly", nullable=False)
    notifications_enabled = Column(Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="preferences")


class FoodLog(Base):
    __tablename__ = "food_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    log_date = Column(Date, default=date.today, nullable=False, index=True)
    meal_type = Column(String(32), nullable=False)  # breakfast, lunch, dinner, snack, beverage
    food_name = Column(String(200), nullable=False)
    matched_food_key = Column(String(120), nullable=True)
    quantity = Column(Float, default=1.0, nullable=False)
    serving_unit = Column(String(64), default="serving", nullable=False)
    serving_grams = Column(Float, default=100.0, nullable=False)
    calories_est = Column(Float, default=0.0, nullable=False)
    protein_g = Column(Float, default=0.0, nullable=False)
    carbs_g = Column(Float, default=0.0, nullable=False)
    fat_g = Column(Float, default=0.0, nullable=False)
    fiber_g = Column(Float, default=0.0, nullable=False)
    nutrition_source = Column(String(64), default="curated_db", nullable=False)
    uncertainty_note = Column(String(255), default="Approximate nutritional estimate", nullable=False)
    notes = Column(Text, nullable=True)
    logged_via = Column(String(32), default="manual", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="food_logs")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    log_date = Column(Date, default=date.today, nullable=False, index=True)
    activity_type = Column(String(32), nullable=False)  # walking, running, cycling, gym, sports, other
    activity_name = Column(String(160), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    intensity = Column(String(32), default="moderate", nullable=False)  # light, moderate, vigorous
    notes = Column(Text, nullable=True)
    logged_via = Column(String(32), default="manual", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="activity_logs")


class HydrationLog(Base):
    __tablename__ = "hydration_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    log_date = Column(Date, default=date.today, nullable=False, index=True)
    amount_ml = Column(Integer, nullable=False)
    beverage_type = Column(String(64), default="water", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="hydration_logs")


class SleepLog(Base):
    __tablename__ = "sleep_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    log_date = Column(Date, default=date.today, nullable=False, index=True)
    duration_hours = Column(Float, nullable=False)
    quality = Column(String(32), default="good", nullable=False)  # poor, fair, good, excellent
    bedtime = Column(String(32), nullable=True)
    wake_time = Column(String(32), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="sleep_logs")


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), default="Wellness Assistant", nullable=False)
    is_onboarding = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="conversations")
    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="ChatMessage.created_at")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("chat_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(32), nullable=False)  # user | assistant | system
    content = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation = relationship("ChatConversation", back_populates="messages")
