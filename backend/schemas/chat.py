"""Chat and AI assistant schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    metadata_json: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatConversationResponse(BaseModel):
    id: int
    title: str
    is_onboarding: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatTurnResponse(BaseModel):
    conversation: ChatConversationResponse
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
    provider_used: str
    fallback_used: bool = False
    actions_applied: List[Dict[str, Any]] = Field(default_factory=list)
    calorie_summary: Optional[Dict[str, Any]] = None


class AudioTranscribeRequest(BaseModel):
    audio_base64: str = Field(min_length=1, max_length=10_000_000)
    mime_type: str = Field(default="audio/webm", max_length=120)
    lang: str = Field(default="en-IN", max_length=32)


class AudioTranscribeResponse(BaseModel):
    transcript: str
    provider: str
    available: bool
    detail: str
