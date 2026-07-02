from __future__ import annotations

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.errors import AppException, ErrorCode, forbidden, unauthorized
from app.core.security import decode_token
from app.db.models import User
from app.db.session import get_db


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise unauthorized("Missing bearer token")

    token = authorization.replace("Bearer ", "", 1).strip()
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise unauthorized("Invalid token type")

    user_id = payload.get("sub")
    user = db.get(User, user_id)
    if not user:
        raise unauthorized("User not found")
    if user.status != "active":
        raise AppException(ErrorCode.FORBIDDEN, "Account is not active")
    return user


def require_roles(*roles: str):
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise forbidden("Insufficient permission")
        return current_user

    return _checker
