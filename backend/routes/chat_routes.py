"""AI wellness chatbot API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.ai.ai_service import list_provider_statuses, process_chat_message
from backend.ai.transcription_service import transcribe_audio_base64
from backend.auth.security import get_current_user
from backend.db.session import get_db
from backend.models.models import ChatConversation, ChatMessage, User, UserProfile
from backend.schemas.chat import (
    AudioTranscribeRequest,
    AudioTranscribeResponse,
    ChatConversationResponse,
    ChatMessageRequest,
    ChatMessageResponse,
    ChatTurnResponse,
)

router = APIRouter(prefix="/api/chat", tags=["AI Wellness Assistant"])


@router.get("/providers")
def get_providers(_current_user: User = Depends(get_current_user)):
    return {"providers": list_provider_statuses()}


@router.get("/conversations", response_model=List[ChatConversationResponse])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ChatConversation)
        .filter(ChatConversation.user_id == current_user.id)
        .order_by(ChatConversation.updated_at.desc())
        .all()
    )


@router.post("/conversations", response_model=ChatConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    name = profile.name if profile else "there"
    convo = ChatConversation(user_id=current_user.id, title="Wellness Chat", is_onboarding=False)
    db.add(convo)
    db.flush()
    welcome = ChatMessage(
        conversation_id=convo.id,
        user_id=current_user.id,
        role="assistant",
        content=f"Hi {name}! How can I support your nutrition, movement, or wellness today?",
    )
    db.add(welcome)
    db.commit()
    db.refresh(convo)
    return convo


@router.get("/conversations/{conversation_id}/messages", response_model=List[ChatMessageResponse])
def get_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convo = (
        db.query(ChatConversation)
        .filter(ChatConversation.id == conversation_id, ChatConversation.user_id == current_user.id)
        .first()
    )
    if not convo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation_id, ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )


@router.delete("/conversations/{conversation_id}/messages", status_code=status.HTTP_204_NO_CONTENT)
def clear_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convo = (
        db.query(ChatConversation)
        .filter(ChatConversation.id == conversation_id, ChatConversation.user_id == current_user.id)
        .first()
    )
    if not convo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.user_id == current_user.id,
    ).delete()
    db.commit()


@router.post("/transcribe", response_model=AudioTranscribeResponse)
async def transcribe_voice(
    payload: AudioTranscribeRequest,
    _current_user: User = Depends(get_current_user),
):
    return await transcribe_audio_base64(
        audio_base64=payload.audio_base64,
        mime_type=payload.mime_type,
        lang=payload.lang,
    )


@router.post("/message", response_model=ChatTurnResponse)
async def send_chat_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convo = None
    if payload.conversation_id is not None:
        convo = (
            db.query(ChatConversation)
            .filter(ChatConversation.id == payload.conversation_id, ChatConversation.user_id == current_user.id)
            .first()
        )
        if not convo:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    else:
        convo = (
            db.query(ChatConversation)
            .filter(ChatConversation.user_id == current_user.id)
            .order_by(ChatConversation.updated_at.desc())
            .first()
        )
        if not convo:
            convo = ChatConversation(user_id=current_user.id, title="Wellness Assistant", is_onboarding=not current_user.onboarding_completed)
            db.add(convo)
            db.commit()
            db.refresh(convo)

    user_msg, assistant_msg, provider_used, fallback_used, actions, calorie_summary = await process_chat_message(
        db=db,
        user=current_user,
        conversation=convo,
        user_text=payload.message,
    )
    db.refresh(convo)
    return ChatTurnResponse(
        conversation=ChatConversationResponse.model_validate(convo),
        user_message=ChatMessageResponse.model_validate(user_msg),
        assistant_message=ChatMessageResponse.model_validate(assistant_msg),
        provider_used=provider_used,
        fallback_used=fallback_used,
        actions_applied=actions,
        calorie_summary=calorie_summary,
    )
