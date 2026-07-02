from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import AppException, ErrorCode
from app.db.models import RewardMember, User
from app.db.session import get_db
from app.routers.rewards import _ensure_members
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/picker")


@router.get("/pick", summary="随机抽选一名成员")
def pick(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    members = _ensure_members(db, current_user.id)
    if not members:
        raise AppException(ErrorCode.RESOURCE_NOT_FOUND, "还没有可抽选的成员")
    chosen = secrets.choice(members)
    return ApiResponse(
        data={"member_id": chosen.id, "name": chosen.name, "emoji": chosen.emoji, "badge": chosen.badge}
    )
