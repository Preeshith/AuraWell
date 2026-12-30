"""Authentication API routes."""

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.auth.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.config import get_settings
from backend.db.session import get_db
from backend.models.models import (
    ChatConversation,
    ChatMessage,
    User,
    UserPreference,
    UserProfile,
)
from backend.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        onboarding_completed=False,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        name=payload.name.strip(),
        age=payload.age,
        age_range=payload.age_range,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        sex=payload.sex,
        activity_level=payload.activity_level or "moderate",
        goal_weight_kg=payload.goal_weight_kg,
        target_date=payload.target_date,
        dietary_preferences=payload.dietary_preferences,
        food_allergies=payload.food_allergies,
        dietary_restrictions=payload.dietary_restrictions,
        fitness_interests=payload.fitness_interests,
        favourite_activities=payload.favourite_activities,
        wellness_goals=payload.wellness_goals,
    )
    prefs = UserPreference(user_id=user.id)
    db.add(profile)
    db.add(prefs)

    # Create initial onboarding conversation with greeting
    convo = ChatConversation(
        user_id=user.id,
        title="Getting to Know You",
        is_onboarding=True,
    )
    db.add(convo)
    db.flush()

    greeting = ChatMessage(
        conversation_id=convo.id,
        user_id=user.id,
        role="assistant",
        content=(
            f"Hello {profile.name}! I'm your personal wellness assistant. "
            "Let's get to know your daily routine—what do you usually have for breakfast, lunch, and dinner, "
            "and what kinds of movement or sports do you enjoy?"
        ),
    )
    db.add(greeting)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/logout")
def logout(_current_user: User = Depends(get_current_user)):
    return {"message": "Logged out successfully. Please discard your client token."}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()

    # Always return a uniform response to prevent user enumeration
    response = {
        "message": "If an account with that email exists, password reset instructions have been prepared.",
        "email_delivery_configured": settings.PASSWORD_RESET_EMAIL_ENABLED,
    }

    if user:
        token = secrets.token_urlsafe(24)
        user.password_reset_token = token
        user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.commit()
        # In non-SMTP local/test environments, expose reset_token only when APP_ENV is development/test
        if settings.APP_ENV in ("development", "test") and not settings.PASSWORD_RESET_EMAIL_ENABLED:
            response["dev_reset_token"] = token

    return response


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .filter(User.password_reset_token == payload.token)
        .first()
    )
    if not user or not user.password_reset_expires_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")

    expires = user.password_reset_expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user.hashed_password = hash_password(payload.new_password)
    user.password_reset_token = None
    user.password_reset_expires_at = None
    db.commit()
    return {"message": "Password updated successfully. You can now log in."}
