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
from app.db.models import Exam, User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/exams")


class ExamRequest(BaseModel):
    subject: str
    exam_date: datetime
    scope: str
    target_score: int


class ExamResultRequest(BaseModel):
    actual_score: int
    notes: str | None = None


def _serialize(exam: Exam) -> dict:
    return {
        "exam_id": exam.id,
        "user_id": exam.user_id,
        "subject": exam.subject,
        "exam_date": exam.exam_date.isoformat(),
        "scope": exam.scope,
        "target_score": exam.target_score,
        "actual_score": exam.actual_score,
        "notes": exam.notes,
    }


def _get_owned_exam(db: Session, exam_id: str, user_id: str) -> Exam:
    exam = db.get(Exam, exam_id)
    if exam is None or exam.user_id != user_id:
        raise not_found("Exam not found")
    return exam


@router.post("", summary="Create an exam record")
def create_exam(payload: ExamRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    exam = Exam(id=f"exm_{uuid4().hex[:8]}", user_id=current_user.id, **payload.model_dump())
    db.add(exam)
    db.commit()
    return ApiResponse(data={"exam_id": exam.id})


@router.get("", summary="List exam records")
def list_exams(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    subject: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    stmt = select(Exam).where(Exam.user_id == current_user.id)
    if subject:
        stmt = stmt.where(Exam.subject == subject)
    exams = db.scalars(stmt).all()
    return ApiResponse(data=paginate([_serialize(e) for e in exams], page, page_size))


@router.put("/{exam_id}", summary="Update an exam record")
def update_exam(exam_id: str, payload: ExamRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    exam = _get_owned_exam(db, exam_id, current_user.id)
    for field, value in payload.model_dump().items():
        setattr(exam, field, value)
    db.commit()
    return ApiResponse(data=_serialize(exam))


@router.post("/{exam_id}/result", summary="Record an exam result")
def record_result(exam_id: str, payload: ExamResultRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    exam = _get_owned_exam(db, exam_id, current_user.id)
    exam.actual_score = payload.actual_score
    exam.notes = payload.notes
    db.commit()
    return ApiResponse(data=_serialize(exam))


@router.get("/trends", summary="Get exam performance trends")
def trends(
    subject: str | None = None,
    period: str = "90d",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    stmt = select(Exam).where(Exam.user_id == current_user.id, Exam.actual_score.is_not(None))
    if subject:
        stmt = stmt.where(Exam.subject == subject)
    exams = db.scalars(stmt.order_by(Exam.exam_date)).all()
    scores = [e.actual_score for e in exams if e.actual_score is not None]
    avg = round(sum(scores) / len(scores), 2) if scores else None
    return ApiResponse(
        data={"subject": subject, "period": period, "count": len(scores), "average_score": avg, "scores": scores}
    )
