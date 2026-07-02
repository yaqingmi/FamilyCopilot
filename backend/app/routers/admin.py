from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.core.errors import not_found
from app.core.pagination import paginate
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/admin")


class UserStatusRequest(BaseModel):
    status: str


@router.get("/users", summary="List users (admin)")
def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    role: str | None = None,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse:
    stmt = select(User)
    if role:
        stmt = stmt.where(User.role == role)
    rows = db.scalars(stmt).all()
    items = [
        {
            "user_id": u.id,
            "username": u.username,
            "email": u.email,
            "role": u.role,
            "status": u.status,
            "email_verified": u.email_verified,
        }
        for u in rows
    ]
    return ApiResponse(data=paginate(items, page, page_size))


@router.patch("/users/{user_id}/status", summary="Update user status (admin)")
def update_user_status(
    user_id: str,
    payload: UserStatusRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse:
    user = db.get(User, user_id)
    if user is None:
        raise not_found("User not found")
    user.status = payload.status
    db.commit()
    return ApiResponse(data={"updated": True})
