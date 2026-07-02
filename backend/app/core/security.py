from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import jwt

from app.core.config import settings
from app.core.errors import AppException, ErrorCode, unauthorized


def _encode_token(payload: dict[str, Any], expires_in: int, jti: str | None = None) -> str:
    now = datetime.now(timezone.utc)
    payload_data = {
        **payload,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
        "jti": jti or str(uuid4()),
    }
    return jwt.encode(payload_data, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: str, role: str) -> str:
    return _encode_token({"sub": user_id, "role": role, "type": "access"}, settings.access_token_expire_seconds)


def create_refresh_token(user_id: str, jti: str) -> str:
    return _encode_token({"sub": user_id, "type": "refresh"}, settings.refresh_token_expire_seconds, jti=jti)


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise AppException(ErrorCode.TOKEN_EXPIRED, "Token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise unauthorized("Invalid token") from exc
