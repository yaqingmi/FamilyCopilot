from __future__ import annotations

import secrets
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import AppException, ErrorCode, not_found
from app.db.models import OutingIdea, RewardMember, User
from app.db.session import get_db
from app.routers.rewards import _ensure_members
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/outings")

DEFAULT_IDEAS = [
    {"name": "去公园", "icon": "🌳"},
    {"name": "骑自行车", "icon": "🚲"},
    {"name": "去游泳", "icon": "🏊"},
    {"name": "看电影", "icon": "🎬"},
    {"name": "逛书店", "icon": "📚"},
    {"name": "去博物馆", "icon": "🏛️"},
    {"name": "野餐", "icon": "🧺"},
    {"name": "打羽毛球", "icon": "🏸"},
    {"name": "画画", "icon": "🎨"},
    {"name": "烘焙", "icon": "🧁"},
    {"name": "放风筝", "icon": "🪁"},
    {"name": "逛动物园", "icon": "🦁"},
]


class IdeaCreate(BaseModel):
    name: str
    icon: str = "🎉"


def _serialize(i: OutingIdea) -> dict:
    return {"idea_id": i.id, "name": i.name, "icon": i.icon}


def _ensure_ideas(db: Session, user_id: str) -> list[OutingIdea]:
    ideas = db.scalars(select(OutingIdea).where(OutingIdea.user_id == user_id)).all()
    if not ideas:
        for spec in DEFAULT_IDEAS:
            db.add(OutingIdea(id=f"idea_{uuid4().hex[:8]}", user_id=user_id, **spec))
        db.commit()
        ideas = db.scalars(select(OutingIdea).where(OutingIdea.user_id == user_id)).all()
    return list(ideas)


@router.get("", summary="获取出去玩的好主意列表")
def list_ideas(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    ideas = _ensure_ideas(db, current_user.id)
    return ApiResponse(data={"items": [_serialize(i) for i in ideas]})


@router.post("", summary="新增点子")
def create_idea(payload: IdeaCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    idea = OutingIdea(id=f"idea_{uuid4().hex[:8]}", user_id=current_user.id, name=payload.name, icon=payload.icon)
    db.add(idea)
    db.commit()
    db.refresh(idea)
    return ApiResponse(data=_serialize(idea))


@router.delete("/{idea_id}", summary="删除点子")
def delete_idea(idea_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    idea = db.get(OutingIdea, idea_id)
    if idea is None or idea.user_id != current_user.id:
        raise not_found("点子不存在")
    db.delete(idea)
    db.commit()
    return ApiResponse(data={"deleted": True})


@router.get("/suggest", summary="随机推荐一个点子和提议人")
def suggest(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    ideas = _ensure_ideas(db, current_user.id)
    if not ideas:
        raise AppException(ErrorCode.RESOURCE_NOT_FOUND, "还没有点子")
    members = _ensure_members(db, current_user.id)
    idea = secrets.choice(ideas)
    proposer = secrets.choice(members) if members else None
    return ApiResponse(
        data={
            "idea": _serialize(idea),
            "proposer": (
                {"name": proposer.name, "emoji": proposer.emoji, "badge": proposer.badge} if proposer else None
            ),
        }
    )
