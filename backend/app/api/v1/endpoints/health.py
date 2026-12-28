"""Health check and system status endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rbac import require_permissions
from app.models.auth import User

router = APIRouter(tags=["Health"])
settings = get_settings()


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Public liveness and database connectivity check."""
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {
        "status": "healthy" if db_ok else "degraded",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": "connected" if db_ok else "disconnected",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/detailed")
def detailed_health(
    _current_user: User = Depends(require_permissions("system:health")),
    db: Session = Depends(get_db),
):
    """Protected detailed health check for Admin and Super Admin."""
    user_count = db.query(User).count()
    return {
        "status": "healthy",
        "environment": settings.APP_ENV,
        "database_backend": "sqlite" if settings.is_sqlite else "postgresql",
        "total_users": user_count,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
