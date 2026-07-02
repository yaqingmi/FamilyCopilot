from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from app.core.config import settings

if TYPE_CHECKING:
    from redis import Redis


@lru_cache(maxsize=1)
def get_redis() -> "Redis | None":
    """Return a singleton Redis client, or None when Redis is disabled/unavailable.

    Callers must treat a None return as "cache unavailable" and degrade gracefully.
    """
    if not settings.redis_enabled:
        return None
    try:
        import redis

        client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
        client.ping()
        return client
    except Exception:
        return None


# --- Refresh token blacklist (fast path before DB) ---

_BLACKLIST_PREFIX = "rt:blacklist:"


def blacklist_refresh_jti(jti: str, ttl_seconds: int | None = None) -> None:
    client = get_redis()
    if client is None or not jti:
        return
    ttl = ttl_seconds if ttl_seconds is not None else settings.refresh_token_expire_seconds
    client.setex(f"{_BLACKLIST_PREFIX}{jti}", ttl, "1")


def is_refresh_jti_blacklisted(jti: str) -> bool:
    client = get_redis()
    if client is None or not jti:
        return False
    return client.exists(f"{_BLACKLIST_PREFIX}{jti}") == 1
