from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import not_found
from app.db.models import ScheduleItem, User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/schedules")


class ScheduleRequest(BaseModel):
    type: str
    title: str
    start_time: datetime
    end_time: datetime
    reminder_minutes: int | None = None


class ConflictRequest(BaseModel):
    start_time: datetime
    end_time: datetime


def _serialize(item: ScheduleItem) -> dict:
    return {
        "item_id": item.id,
        "user_id": item.user_id,
        "type": item.type,
        "title": item.title,
        "start_time": item.start_time.isoformat(),
        "end_time": item.end_time.isoformat(),
        "reminder_minutes": item.reminder_minutes,
    }


def _get_owned_item(db: Session, item_id: str, user_id: str) -> ScheduleItem:
    item = db.get(ScheduleItem, item_id)
    if item is None or item.user_id != user_id:
        raise not_found("Schedule item not found")
    return item


@router.post("/items", summary="Create a schedule item")
def create_item(payload: ScheduleRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    item = ScheduleItem(id=f"sch_{uuid4().hex[:8]}", user_id=current_user.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ApiResponse(data=_serialize(item))


@router.get("/items", summary="List schedule items")
def list_items(
    view: str = "week",
    start: datetime | None = None,
    end: datetime | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    stmt = select(ScheduleItem).where(ScheduleItem.user_id == current_user.id)
    if start and end:
        stmt = stmt.where(ScheduleItem.start_time <= end, ScheduleItem.end_time >= start)
    items = db.scalars(stmt.order_by(ScheduleItem.start_time)).all()
    return ApiResponse(data={"view": view, "items": [_serialize(i) for i in items]})


@router.post("/conflicts/check", summary="Check schedule conflicts")
def check_conflicts(payload: ConflictRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    stmt = select(ScheduleItem).where(
        ScheduleItem.user_id == current_user.id,
        ScheduleItem.start_time < payload.end_time,
        ScheduleItem.end_time > payload.start_time,
    )
    conflicts = [{"item_id": i.id, "title": i.title} for i in db.scalars(stmt).all()]
    return ApiResponse(data={"has_conflict": len(conflicts) > 0, "conflicts": conflicts})


@router.put("/items/{item_id}", summary="Update a schedule item")
def update_item(item_id: str, payload: ScheduleRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    item = _get_owned_item(db, item_id, current_user.id)
    for field, value in payload.model_dump().items():
        setattr(item, field, value)
    db.commit()
    return ApiResponse(data=_serialize(item))


@router.delete("/items/{item_id}", summary="Delete a schedule item")
def delete_item(item_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    item = _get_owned_item(db, item_id, current_user.id)
    db.delete(item)
    db.commit()
    return ApiResponse(data={"deleted": True})
