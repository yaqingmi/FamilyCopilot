from typing import Any

from pydantic import BaseModel, Field


class ApiErrorDetail(BaseModel):
    field: str
    reason: str


class ApiResponse(BaseModel):
    code: str = "OK"
    message: str = "success"
    data: Any = Field(default=None)


class ApiErrorResponse(BaseModel):
    code: str
    message: str
    details: list[ApiErrorDetail] | None = None
    request_id: str | None = None
