"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    analytics_reports,
    auth,
    finance,
    health,
    investments,
    planning,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(finance.router)
api_router.include_router(investments.router)
api_router.include_router(planning.router)
api_router.include_router(analytics_reports.router)
