from __future__ import annotations

import time
from typing import Any

import httpx
import jwt
from jwt import PyJWKClient

from app.core.config import settings
from app.core.errors import ErrorCode, unauthorized

# Cache the OIDC discovery document and JWKS client to avoid per-request network calls.
_OIDC_CACHE: dict[str, Any] = {"fetched_at": 0.0, "config": None}
_JWKS_CLIENT: PyJWKClient | None = None
_OIDC_TTL_SECONDS = 3600


class EntraClaims:
    def __init__(self, subject: str, email: str, name: str | None) -> None:
        self.subject = subject
        self.email = email
        self.name = name


def _get_openid_config() -> dict[str, Any]:
    now = time.time()
    if _OIDC_CACHE["config"] and now - _OIDC_CACHE["fetched_at"] < _OIDC_TTL_SECONDS:
        return _OIDC_CACHE["config"]

    if not settings.entra_openid_config_url:
        raise unauthorized("Entra OpenID configuration URL is not set")

    resp = httpx.get(settings.entra_openid_config_url, timeout=10.0)
    resp.raise_for_status()
    config = resp.json()
    _OIDC_CACHE["config"] = config
    _OIDC_CACHE["fetched_at"] = now
    return config


def _get_jwks_client() -> PyJWKClient:
    global _JWKS_CLIENT
    if _JWKS_CLIENT is None:
        config = _get_openid_config()
        jwks_uri = config.get("jwks_uri")
        if not jwks_uri:
            raise unauthorized("Entra JWKS URI not found")
        _JWKS_CLIENT = PyJWKClient(jwks_uri)
    return _JWKS_CLIENT


def _extract_claims(decoded: dict[str, Any]) -> EntraClaims:
    subject = decoded.get("sub") or decoded.get("oid")
    if not subject:
        raise unauthorized("Entra token missing subject")
    email = (
        decoded.get("email")
        or decoded.get("preferred_username")
        or (decoded.get("emails") or [None])[0]
        or ""
    )
    name = decoded.get("name")
    return EntraClaims(subject=str(subject), email=str(email), name=name)


def validate_entra_token(id_token: str) -> EntraClaims:
    """Validate an Entra External ID token and return normalized claims.

    In local development (ENTRA_DEV_BYPASS=true), tokens are decoded without
    signature verification to allow front-end integration before a tenant is wired up.
    This MUST be disabled in production.
    """
    if not id_token:
        raise unauthorized("Missing Entra token")

    if settings.entra_dev_bypass:
        try:
            decoded = jwt.decode(id_token, options={"verify_signature": False, "verify_aud": False})
        except jwt.InvalidTokenError as exc:
            raise unauthorized("Invalid Entra token (dev mode)") from exc
        return _extract_claims(decoded)

    try:
        config = _get_openid_config()
        signing_key = _get_jwks_client().get_signing_key_from_jwt(id_token)
        decoded = jwt.decode(
            id_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.entra_client_id or None,
            issuer=config.get("issuer"),
            options={"verify_aud": bool(settings.entra_client_id)},
        )
    except jwt.ExpiredSignatureError as exc:
        from app.core.errors import AppException

        raise AppException(ErrorCode.TOKEN_EXPIRED, "Entra token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise unauthorized("Invalid Entra token") from exc

    return _extract_claims(decoded)
