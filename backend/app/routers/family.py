from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.core.errors import not_found
from app.db.models import FamilyLink, FamilyTask, FamilyTaskComment, User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/family")


class FamilyLinkRequest(BaseModel):
    student_user_id: str
    permission_level: str = "full"


class FamilyTaskRequest(BaseModel):
    title: str
    assignee_user_id: str
    due_date: datetime


class FamilyCommentRequest(BaseModel):
    content: str


@router.post("/links", summary="Create a guardian-student link")
def create_link(
    payload: FamilyLinkRequest,
    current_user: User = Depends(require_roles("guardian", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse:
    link = FamilyLink(
        id=f"flk_{uuid4().hex[:8]}",
        guardian_user_id=current_user.id,
        student_user_id=payload.student_user_id,
        permission_level=payload.permission_level,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return ApiResponse(
        data={
            "link_id": link.id,
            "guardian_user_id": link.guardian_user_id,
            "student_user_id": link.student_user_id,
            "permission_level": link.permission_level,
            "created_at": link.created_at.isoformat(),
        }
    )


@router.get("/links", summary="List family links")
def list_links(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    stmt = select(FamilyLink).where(
        or_(FamilyLink.guardian_user_id == current_user.id, FamilyLink.student_user_id == current_user.id)
    )
    items = [
        {
            "link_id": l.id,
            "guardian_user_id": l.guardian_user_id,
            "student_user_id": l.student_user_id,
            "permission_level": l.permission_level,
        }
        for l in db.scalars(stmt).all()
    ]
    return ApiResponse(data={"items": items})


@router.post("/tasks", summary="Assign a family task")
def create_family_task(payload: FamilyTaskRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    task = FamilyTask(
        id=f"ftk_{uuid4().hex[:8]}",
        title=payload.title,
        assignee_user_id=payload.assignee_user_id,
        creator_user_id=current_user.id,
        due_date=payload.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return ApiResponse(
        data={
            "task_id": task.id,
            "title": task.title,
            "assignee_user_id": task.assignee_user_id,
            "creator_user_id": task.creator_user_id,
            "due_date": task.due_date.isoformat(),
        }
    )


@router.post("/tasks/{task_id}/comments", summary="Comment on a family task")
def add_comment(task_id: str, payload: FamilyCommentRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    task = db.get(FamilyTask, task_id)
    if task is None:
        raise not_found("Task not found")

    comment = FamilyTaskComment(
        id=f"cmt_{uuid4().hex[:8]}",
        task_id=task_id,
        user_id=current_user.id,
        content=payload.content,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return ApiResponse(
        data={
            "comment_id": comment.id,
            "user_id": comment.user_id,
            "content": comment.content,
            "created_at": comment.created_at.isoformat(),
        }
    )


@router.get("/weekly-summary", summary="Get a weekly family summary")
def weekly_summary(
    week_start: datetime,
    current_user: User = Depends(require_roles("guardian", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse:
    end_dt = week_start + timedelta(days=7)
    stmt = select(FamilyTask).where(FamilyTask.due_date >= week_start, FamilyTask.due_date < end_dt)
    tasks = [
        {
            "task_id": t.id,
            "title": t.title,
            "assignee_user_id": t.assignee_user_id,
            "due_date": t.due_date.isoformat(),
        }
        for t in db.scalars(stmt).all()
    ]
    return ApiResponse(data={"week_start": week_start.isoformat(), "task_count": len(tasks), "tasks": tasks})
