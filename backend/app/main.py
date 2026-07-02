from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.error_handlers import register_exception_handlers
from app.core.openapi import setup_openapi
from app.core.rate_limit import RateLimitMiddleware
from app.routers import api_router
from app.schemas.common import ApiResponse

tags_metadata = [
    {"name": "auth", "description": "Authentication, token exchange, refresh and logout."},
    {"name": "profiles", "description": "User profile management (age, gender, occupation, grade, school)."},
    {"name": "ai", "description": "AI assistant conversations and messages."},
    {"name": "homework", "description": "Homework task lifecycle."},
    {"name": "exams", "description": "Exam plans, results and trends."},
    {"name": "schedules", "description": "Time scheduling and conflict detection."},
    {"name": "family", "description": "Family coordination: links, tasks and summaries."},
    {"name": "notifications", "description": "User notifications."},
    {"name": "admin", "description": "Administrative operations."},
]

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="FamilyCopilot backend API. Auth chain: React -> Entra External ID -> FastAPI -> JWT.",
    openapi_tags=tags_metadata,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)

register_exception_handlers(app)
setup_openapi(app)
app.include_router(api_router)


@app.get("/health", tags=["admin"])
def healthcheck() -> ApiResponse:
    return ApiResponse(data={"status": "ok", "env": settings.app_env})
