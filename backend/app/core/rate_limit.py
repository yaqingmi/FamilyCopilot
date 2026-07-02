from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.core.errors import ErrorCode
from app.core.redis_client import get_redis

_RATE_PREFIX = "rl:"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Fixed-window rate limiter backed by Redis.

    Limits are applied per client identity (bearer token if present, else client IP).
    When Redis is unavailable, requests are allowed (fail-open) to avoid hard outages.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        client = get_redis()
        if client is None:
            return await call_next(request)

        identity = self._client_identity(request)
        window = settings.rate_limit_window_seconds
        limit = settings.rate_limit_requests
        key = f"{_RATE_PREFIX}{identity}:{request.url.path}"

        try:
            current = client.incr(key)
            if current == 1:
                client.expire(key, window)
            if current > limit:
                ttl = client.ttl(key)
                retry_after = ttl if ttl and ttl > 0 else window
                return JSONResponse(
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                    content={
                        "code": ErrorCode.RATE_LIMITED,
                        "message": "Too many requests",
                        "request_id": request.headers.get("X-Request-Id", ""),
                    },
                )
        except Exception:
            return await call_next(request)

        return await call_next(request)

    @staticmethod
    def _client_identity(request: Request) -> str:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return f"tok:{hash(auth) & 0xFFFFFFFF}"
        client = request.client
        return f"ip:{client.host if client else 'unknown'}"
