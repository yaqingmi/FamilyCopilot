from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.errors import AppException, ErrorCode, conflict, unauthorized
from app.core.passwords import hash_password, verify_password
from app.core.redis_client import blacklist_refresh_jti, is_refresh_jti_blacklisted
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.db.models import EmailToken, Profile, RefreshToken, User
from app.db.session import get_db
from app.schemas.common import ApiResponse
from app.services.email_service import send_code_email

router = APIRouter(prefix="/auth")


class RegisterRequest(BaseModel):
    # 用户名仅允许字母、数字、下划线，3-50 位（不支持中文/空格等）。
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_]+$")
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str


class LoginRequest(BaseModel):
    username: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str
    new_password: str = Field(min_length=6, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


def _issue_tokens(db: Session, user: User) -> dict:
    jti = uuid4().hex
    db.add(RefreshToken(jti=jti, user_id=user.id, revoked=False))
    db.commit()
    return {
        "access_token": create_access_token(user.id, user.role),
        "refresh_token": create_refresh_token(user.id, jti),
        "token_type": "Bearer",
        "expires_in": settings.access_token_expire_seconds,
    }


def _create_and_send_code(db: Session, user: User, purpose: str) -> str:
    # 让该用户该用途的旧验证码失效。
    olds = db.scalars(
        select(EmailToken).where(
            EmailToken.user_id == user.id, EmailToken.purpose == purpose, EmailToken.used.is_(False)
        )
    ).all()
    for t in olds:
        t.used = True

    code = f"{secrets.randbelow(1000000):06d}"
    db.add(
        EmailToken(
            id=f"etk_{uuid4().hex[:8]}",
            user_id=user.id,
            purpose=purpose,
            code=code,
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.email_code_ttl_seconds),
            used=False,
        )
    )
    db.commit()
    send_code_email(user.email, purpose, code)
    return code


def _consume_code(db: Session, user: User, purpose: str, code: str) -> None:
    token = db.scalar(
        select(EmailToken)
        .where(
            EmailToken.user_id == user.id,
            EmailToken.purpose == purpose,
            EmailToken.code == code,
            EmailToken.used.is_(False),
        )
        .order_by(EmailToken.created_at.desc())
    )
    if token is None:
        raise AppException(ErrorCode.VALIDATION_ERROR, "验证码不正确")
    expires = token.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise AppException(ErrorCode.VALIDATION_ERROR, "验证码已过期，请重新获取")
    token.used = True
    db.commit()


@router.post("/register", summary="邮箱注册（用户名+密码），发送邮箱验证码")
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> ApiResponse:
    email = str(payload.email)
    existing_email = db.scalar(select(User).where(User.email == email))
    existing_username = db.scalar(select(User).where(User.username == payload.username))

    # 邮箱已存在且已验证 -> 真正的冲突
    if existing_email and existing_email.email_verified:
        raise conflict("邮箱已被注册")
    # 用户名被「另一个」账户占用 -> 冲突
    if existing_username and (existing_email is None or existing_username.id != existing_email.id):
        raise conflict("用户名已被占用")

    if existing_email and not existing_email.email_verified:
        # 邮箱存在但从未验证：允许覆盖（更新用户名/密码），并重新发送验证码。
        existing_email.username = payload.username
        existing_email.password_hash = hash_password(payload.password)
        db.commit()
        user = existing_email
    else:
        user = User(
            id=f"usr_{uuid4().hex[:8]}",
            username=payload.username,
            email=email,
            password_hash=hash_password(payload.password),
            role="student",
            status="active",
            email_verified=False,
        )
        db.add(user)
        db.flush()
        db.add(Profile(user_id=user.id, occupation="student"))
        db.commit()

    code = _create_and_send_code(db, user, "verify")
    data: dict = {"email": user.email, "email_verified": False}
    if settings.auth_return_code:
        data["dev_code"] = code
    return ApiResponse(message="注册成功，请查收邮箱验证码", data=data)


@router.post("/verify-email", summary="校验邮箱验证码并激活账户")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)) -> ApiResponse:
    user = db.scalar(select(User).where(User.email == str(payload.email)))
    if user is None:
        raise AppException(ErrorCode.RESOURCE_NOT_FOUND, "邮箱未注册")
    _consume_code(db, user, "verify", payload.code)
    user.email_verified = True
    db.commit()
    return ApiResponse(message="邮箱验证成功，请登录", data={"email_verified": True})


@router.post("/resend-code", summary="重新发送邮箱验证码")
def resend_code(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> ApiResponse:
    user = db.scalar(select(User).where(User.email == str(payload.email)))
    if user is None:
        raise AppException(ErrorCode.RESOURCE_NOT_FOUND, "邮箱未注册")
    if user.email_verified:
        return ApiResponse(message="邮箱已验证", data={"email_verified": True})
    code = _create_and_send_code(db, user, "verify")
    data: dict = {"sent": True}
    if settings.auth_return_code:
        data["dev_code"] = code
    return ApiResponse(message="验证码已重新发送", data=data)


@router.post("/login", summary="用户名或邮箱 + 密码登录")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> ApiResponse:
    # 允许用用户名或邮箱登录：username 字段可以填用户名，也可以填邮箱。
    identifier = payload.username.strip()
    user = db.scalar(
        select(User).where((User.username == identifier) | (User.email == identifier))
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise unauthorized("用户名/邮箱或密码错误")
    if not user.email_verified:
        raise AppException(ErrorCode.EMAIL_NOT_VERIFIED, "邮箱尚未验证，请先完成验证")
    if user.status != "active":
        raise AppException(ErrorCode.FORBIDDEN, "账户已被冻结")

    tokens = _issue_tokens(db, user)
    tokens["user"] = {"user_id": user.id, "role": user.role, "email_verified": user.email_verified}
    return ApiResponse(message="登录成功", data=tokens)


@router.post("/forgot-password", summary="发送密码重置码到邮箱")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> ApiResponse:
    user = db.scalar(select(User).where(User.email == str(payload.email)))
    # 出于安全考虑，邮箱不存在也返回成功，避免枚举用户。
    data: dict = {"sent": True}
    if user is not None:
        code = _create_and_send_code(db, user, "reset")
        if settings.auth_return_code:
            data["dev_code"] = code
    return ApiResponse(message="若邮箱已注册，重置码已发送", data=data)


@router.post("/reset-password", summary="使用邮箱验证码重置密码")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> ApiResponse:
    user = db.scalar(select(User).where(User.email == str(payload.email)))
    if user is None:
        raise AppException(ErrorCode.RESOURCE_NOT_FOUND, "邮箱未注册")
    _consume_code(db, user, "reset", payload.code)
    user.password_hash = hash_password(payload.new_password)
    # 重置密码后吊销所有刷新令牌。
    for rt in db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked.is_(False))).all():
        rt.revoked = True
        blacklist_refresh_jti(rt.jti)
    db.commit()
    return ApiResponse(message="密码已重置，请用新密码登录", data={"reset": True})


@router.post("/refresh", summary="轮换刷新令牌并签发新的访问令牌")
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)) -> ApiResponse:
    decoded = decode_token(payload.refresh_token)
    if decoded.get("type") != "refresh":
        raise unauthorized("Invalid token type")

    jti = decoded.get("jti")
    if is_refresh_jti_blacklisted(jti):
        raise unauthorized("Refresh token revoked")

    stored = db.get(RefreshToken, jti)
    if stored is None or stored.revoked:
        raise unauthorized("Refresh token revoked")

    user = db.get(User, decoded.get("sub"))
    if user is None:
        raise unauthorized("User not found")

    stored.revoked = True
    db.commit()
    blacklist_refresh_jti(jti)

    tokens = _issue_tokens(db, user)
    return ApiResponse(
        data={
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "expires_in": tokens["expires_in"],
        }
    )


@router.post("/logout", summary="Logout and revoke refresh token")
def logout(payload: LogoutRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ApiResponse:
    if payload.refresh_token:
        try:
            decoded = decode_token(payload.refresh_token)
            stored = db.get(RefreshToken, decoded.get("jti"))
            if stored and stored.user_id == current_user.id:
                stored.revoked = True
                db.commit()
                blacklist_refresh_jti(decoded.get("jti"))
        except Exception:
            pass
    return ApiResponse(message="logged out", data=None)


@router.get("/me", summary="Get current authenticated user")
def get_me(current_user: User = Depends(get_current_user)) -> ApiResponse:
    return ApiResponse(
        data={
            "user_id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "role": current_user.role,
            "email_verified": current_user.email_verified,
        }
    )
