from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import not_found
from app.core.pagination import paginate
from app.db.models import HomeworkTask, User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/homework")


class HomeworkRequest(BaseModel):
    title: str
    subject: str
    due_date: datetime
    priority: str = "medium"
    status: str = "not_started"


class HomeworkStatusRequest(BaseModel):
    status: str


def _serialize(task: HomeworkTask) -> dict:
    return {
        "task_id": task.id,
        "user_id": task.user_id,
        "title": task.title,
        "subject": task.subject,
        "due_date": task.due_date.isoformat(),
        "priority": task.priority,
        "status": task.status,
    }


def _get_owned_task(db: Session, task_id: str, user_id: str) -> HomeworkTask:
    task = db.get(HomeworkTask, task_id)
    if task is None or task.user_id != user_id:
        raise not_found("Task not found")
    return task


@router.post("/tasks", summary="Create a homework task")
def create_task(payload: HomeworkRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    task = HomeworkTask(id=f"hw_{uuid4().hex[:8]}", user_id=current_user.id, **payload.model_dump())
    db.add(task)
    db.commit()
    return ApiResponse(message="task created", data={"task_id": task.id})


@router.get("/tasks", summary="List homework tasks")
def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    subject: str | None = None,
    status: str | None = None,
    sort: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    stmt = select(HomeworkTask).where(HomeworkTask.user_id == current_user.id)
    if subject:
        stmt = stmt.where(HomeworkTask.subject == subject)
    if status:
        stmt = stmt.where(HomeworkTask.status == status)
    if sort == "due_date":
        stmt = stmt.order_by(HomeworkTask.due_date)
    tasks = db.scalars(stmt).all()
    return ApiResponse(data=paginate([_serialize(t) for t in tasks], page, page_size))


@router.get("/tasks/{task_id}", summary="Get a homework task")
def get_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    task = _get_owned_task(db, task_id, current_user.id)
    return ApiResponse(data=_serialize(task))


@router.put("/tasks/{task_id}", summary="Update a homework task")
def update_task(task_id: str, payload: HomeworkRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    task = _get_owned_task(db, task_id, current_user.id)
    for field, value in payload.model_dump().items():
        setattr(task, field, value)
    db.commit()
    return ApiResponse(data=_serialize(task))


@router.patch("/tasks/{task_id}/status", summary="Update homework task status")
def update_status(task_id: str, payload: HomeworkStatusRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    task = _get_owned_task(db, task_id, current_user.id)
    task.status = payload.status
    db.commit()
    return ApiResponse(data=_serialize(task))


@router.delete("/tasks/{task_id}", summary="Delete a homework task")
def delete_task(task_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    task = _get_owned_task(db, task_id, current_user.id)
    db.delete(task)
    db.commit()
    return ApiResponse(data={"deleted": True})
