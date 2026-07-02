from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.models import Profile, User
from app.db.session import get_db
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/profiles")


class ProfileUpdateRequest(BaseModel):
    age: int | None = None
    gender: str | None = None
    occupation: str | None = None
    grade: str | None = None
    school: str | None = None


def _serialize(profile: Profile) -> dict:
    return {
        "user_id": profile.user_id,
        "age": profile.age,
        "gender": profile.gender,
        "occupation": profile.occupation,
        "grade": profile.grade,
        "school": profile.school,
    }


@router.get("/me", summary="Get current user's profile")
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    profile = db.get(Profile, current_user.id)
    if profile is None:
        profile = Profile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return ApiResponse(data=_serialize(profile))


@router.put("/me", summary="Update current user's profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiResponse:
    profile = db.get(Profile, current_user.id)
    if profile is None:
        profile = Profile(user_id=current_user.id)
        db.add(profile)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    return ApiResponse(message="profile updated", data={"updated": True})
