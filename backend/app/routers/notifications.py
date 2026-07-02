from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import not_found
from app.core.pagination import paginate
from app.db.models import Notification, User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/notifications")


@router.get("", summary="List notifications")
def list_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    rows = db.scalars(
        select(Notification).where(Notification.user_id == current_user.id).order_by(Notification.created_at.desc())
    ).all()
    items = [
        {
            "notification_id": n.id,
            "title": n.title,
            "body": n.body,
            "read": n.read,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]
    return ApiResponse(data=paginate(items, page, page_size))


@router.patch("/{notification_id}/read", summary="Mark a notification as read")
def mark_read(notification_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    n = db.get(Notification, notification_id)
    if n is None or n.user_id != current_user.id:
        raise not_found("Notification not found")
    n.read = True
    db.commit()
    return ApiResponse(data={"updated": True})
