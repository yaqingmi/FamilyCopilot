from fastapi import APIRouter

from app.routers import (
    admin,
    ai,
    auth,
    business,
    exams,
    family,
    homework,
    notifications,
    outings,
    picker,
    profiles,
    rewards,
    schedules,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(profiles.router, tags=["profiles"])
api_router.include_router(ai.router, tags=["ai"])
api_router.include_router(homework.router, tags=["homework"])
api_router.include_router(exams.router, tags=["exams"])
api_router.include_router(schedules.router, tags=["schedules"])
api_router.include_router(family.router, tags=["family"])
api_router.include_router(rewards.router, tags=["rewards"])
api_router.include_router(picker.router, tags=["picker"])
api_router.include_router(business.router, tags=["business"])
api_router.include_router(outings.router, tags=["outings"])
api_router.include_router(notifications.router, tags=["notifications"])
api_router.include_router(admin.router, tags=["admin"])

