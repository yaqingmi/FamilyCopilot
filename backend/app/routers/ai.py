from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import not_found
from app.core.pagination import paginate
from app.db.models import AIConversation, AIMessage, User
from app.db.session import get_db
from app.schemas.common import ApiResponse
from app.services.ai_service import generate_reply

router = APIRouter(prefix="/ai")


class CreateConversationRequest(BaseModel):
    title: str


class MessageRequest(BaseModel):
    message: str
    context: dict | None = None


def _get_owned_conversation(db: Session, conversation_id: str, user_id: str) -> AIConversation:
    conv = db.get(AIConversation, conversation_id)
    if conv is None or conv.user_id != user_id:
        raise not_found("Conversation not found")
    return conv


@router.post("/conversations", summary="Create an AI conversation")
def create_conversation(
    payload: CreateConversationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    conv = AIConversation(id=f"conv_{uuid4().hex[:8]}", user_id=current_user.id, title=payload.title)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ApiResponse(
        data={"conversation_id": conv.id, "title": conv.title, "created_at": conv.created_at.isoformat()}
    )


@router.post("/conversations/{conversation_id}/messages", summary="Send a message and get an AI reply")
def send_message(
    conversation_id: str,
    payload: MessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    _get_owned_conversation(db, conversation_id, current_user.id)

    result = generate_reply(payload.message, payload.context)
    msg = AIMessage(
        id=f"msg_{uuid4().hex[:8]}",
        conversation_id=conversation_id,
        user_message=payload.message,
        assistant_reply=result.reply,
        safety_filtered=result.safety_filtered,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return ApiResponse(
        data={
            "message_id": msg.id,
            "assistant_reply": msg.assistant_reply,
            "safety_filtered": msg.safety_filtered,
            "created_at": msg.created_at.isoformat(),
        }
    )


@router.get("/conversations/{conversation_id}/messages", summary="List conversation messages")
def list_messages(
    conversation_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    _get_owned_conversation(db, conversation_id, current_user.id)
    rows = db.scalars(
        select(AIMessage).where(AIMessage.conversation_id == conversation_id).order_by(AIMessage.created_at)
    ).all()
    items = [
        {
            "message_id": m.id,
            "user_message": m.user_message,
            "assistant_reply": m.assistant_reply,
            "safety_filtered": m.safety_filtered,
            "created_at": m.created_at.isoformat(),
        }
        for m in rows
    ]
    return ApiResponse(data=paginate(items, page, page_size))
