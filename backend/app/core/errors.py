from __future__ import annotations

from http import HTTPStatus


class ErrorCode:
    OK = "OK"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    CONFLICT = "CONFLICT"
    RATE_LIMITED = "RATE_LIMITED"
    EMAIL_NOT_VERIFIED = "EMAIL_NOT_VERIFIED"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


# Mapping of business error code -> HTTP status code.
CODE_TO_STATUS: dict[str, int] = {
    ErrorCode.OK: HTTPStatus.OK,
    ErrorCode.UNAUTHORIZED: HTTPStatus.UNAUTHORIZED,
    ErrorCode.FORBIDDEN: HTTPStatus.FORBIDDEN,
    ErrorCode.VALIDATION_ERROR: HTTPStatus.UNPROCESSABLE_ENTITY,
    ErrorCode.RESOURCE_NOT_FOUND: HTTPStatus.NOT_FOUND,
    ErrorCode.CONFLICT: HTTPStatus.CONFLICT,
    ErrorCode.RATE_LIMITED: HTTPStatus.TOO_MANY_REQUESTS,
    ErrorCode.EMAIL_NOT_VERIFIED: HTTPStatus.FORBIDDEN,
    ErrorCode.TOKEN_EXPIRED: HTTPStatus.UNAUTHORIZED,
    ErrorCode.INTERNAL_ERROR: HTTPStatus.INTERNAL_SERVER_ERROR,
}


class AppException(Exception):
    """Domain exception carrying a business error code and message."""

    def __init__(self, code: str, message: str, details: list[dict] | None = None) -> None:
        self.code = code
        self.message = message
        self.details = details
        self.http_status = CODE_TO_STATUS.get(code, HTTPStatus.BAD_REQUEST)
        super().__init__(message)


def not_found(message: str = "Resource not found") -> AppException:
    return AppException(ErrorCode.RESOURCE_NOT_FOUND, message)


def forbidden(message: str = "Insufficient permission") -> AppException:
    return AppException(ErrorCode.FORBIDDEN, message)


def unauthorized(message: str = "Unauthorized") -> AppException:
    return AppException(ErrorCode.UNAUTHORIZED, message)


def conflict(message: str = "Resource conflict") -> AppException:
    return AppException(ErrorCode.CONFLICT, message)
