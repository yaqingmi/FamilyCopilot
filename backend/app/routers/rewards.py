from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import not_found
from app.db.models import RewardMember, User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/rewards")

DEFAULT_MEMBERS = [
    {"name": "爸爸", "emoji": "🐵", "badge": "👔"},
    {"name": "妈妈", "emoji": "🐵", "badge": "🌷"},
    {"name": "宝贝", "emoji": "🐵", "badge": "⭐"},
]


class MemberCreate(BaseModel):
    name: str
    emoji: str = "🐵"
    badge: str = "⭐"


class FlowerChange(BaseModel):
    delta: int


def _serialize(m: RewardMember) -> dict:
    return {"member_id": m.id, "name": m.name, "emoji": m.emoji, "badge": m.badge, "flowers": m.flowers}


def _ensure_members(db: Session, user_id: str) -> list[RewardMember]:
    members = db.scalars(select(RewardMember).where(RewardMember.user_id == user_id)).all()
    if not members:
        for spec in DEFAULT_MEMBERS:
            db.add(RewardMember(id=f"mbr_{uuid4().hex[:8]}", user_id=user_id, **spec))
        db.commit()
        members = db.scalars(select(RewardMember).where(RewardMember.user_id == user_id)).all()
    return list(members)


@router.get("/members", summary="获取小红花奖励榜成员")
def list_members(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    members = _ensure_members(db, current_user.id)
    return ApiResponse(data={"items": [_serialize(m) for m in members]})


@router.post("/members", summary="新增成员")
def create_member(payload: MemberCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    member = RewardMember(
        id=f"mbr_{uuid4().hex[:8]}",
        user_id=current_user.id,
        name=payload.name,
        emoji=payload.emoji,
        badge=payload.badge,
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return ApiResponse(data=_serialize(member))


@router.patch("/members/{member_id}/flowers", summary="增减小红花")
def change_flowers(member_id: str, payload: FlowerChange, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    member = db.get(RewardMember, member_id)
    if member is None or member.user_id != current_user.id:
        raise not_found("成员不存在")
    member.flowers = max(0, member.flowers + payload.delta)
    db.commit()
    return ApiResponse(data=_serialize(member))


@router.delete("/members/{member_id}", summary="删除成员")
def delete_member(member_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    member = db.get(RewardMember, member_id)
    if member is None or member.user_id != current_user.id:
        raise not_found("成员不存在")
    db.delete(member)
    db.commit()
    return ApiResponse(data={"deleted": True})
