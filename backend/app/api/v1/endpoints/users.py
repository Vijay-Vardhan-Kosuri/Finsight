"""Admin & Super Admin endpoints for users, RBAC roles, permissions, audit logs, and settings."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import record_audit_log, require_permissions
from app.models.auth import Permission, User
from app.models.system import AuditLog, SystemSetting
from app.schemas.auth import (
    AdminCreateUserRequest,
    AdminUpdateUserRequest,
    PermissionResponse,
    RoleCreateRequest,
    RoleSummary,
    RoleUpdateRequest,
    UserResponse,
)
from app.services import rbac_service

router = APIRouter(tags=["Users & RBAC"])


class SettingUpdateRequest(BaseModel):
    value: str
    description: Optional[str] = None


@router.get("/users")
def list_users(
    search: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _actor: User = Depends(require_permissions("users:read")),
    db: Session = Depends(get_db),
):
    """List users within authorized admin scope."""
    items, total = rbac_service.list_users(db, search=search, skip=skip, limit=limit)
    return {"items": items, "total": total}


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminCreateUserRequest,
    actor: User = Depends(require_permissions("users:write")),
    db: Session = Depends(get_db),
):
    """Create a user with assigned RBAC roles."""
    return rbac_service.admin_create_user(db, actor, payload)


@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: str,
    payload: AdminUpdateUserRequest,
    actor: User = Depends(require_permissions("users:write")),
    db: Session = Depends(get_db),
):
    """Update user status or role assignments."""
    return rbac_service.admin_update_user(db, actor, user_id, payload)


@router.get("/roles", response_model=list[RoleSummary])
def get_roles(
    _actor: User = Depends(require_permissions("roles:read")),
    db: Session = Depends(get_db),
):
    """List all RBAC roles and their permissions."""
    return rbac_service.list_roles(db)


@router.post("/roles", response_model=RoleSummary, status_code=status.HTTP_201_CREATED)
def create_role(
    payload: RoleCreateRequest,
    actor: User = Depends(require_permissions("roles:manage")),
    db: Session = Depends(get_db),
):
    """Create a new custom RBAC role."""
    return rbac_service.create_role(db, actor, payload)


@router.put("/roles/{role_id}", response_model=RoleSummary)
def update_role(
    role_id: str,
    payload: RoleUpdateRequest,
    actor: User = Depends(require_permissions("roles:manage")),
    db: Session = Depends(get_db),
):
    """Update role permissions or status."""
    return rbac_service.update_role(db, actor, role_id, payload)


@router.delete("/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role(
    role_id: str,
    actor: User = Depends(require_permissions("roles:manage")),
    db: Session = Depends(get_db),
):
    """Delete a custom RBAC role."""
    rbac_service.delete_role(db, actor, role_id)


@router.get("/permissions", response_model=list[PermissionResponse])
def list_permissions(
    _actor: User = Depends(require_permissions("roles:read")),
    db: Session = Depends(get_db),
):
    """List all registered RBAC permissions."""
    return db.query(Permission).order_by(Permission.module.asc(), Permission.code.asc()).all()


@router.get("/audit-logs")
def list_audit_logs(
    action: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _actor: User = Depends(require_permissions("audit:read")),
    db: Session = Depends(get_db),
):
    """Retrieve system security and financial audit logs."""
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    logs = query.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": l.id,
                "actor_user_id": l.actor_user_id,
                "actor_email": l.actor_email,
                "action": l.action,
                "resource_type": l.resource_type,
                "resource_id": l.resource_id,
                "status": l.status,
                "ip_address": l.ip_address,
                "details": l.details,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }


@router.get("/settings")
def list_system_settings(
    _actor: User = Depends(require_permissions("system:settings")),
    db: Session = Depends(get_db),
):
    """List all system settings (Super Admin)."""
    items = db.query(SystemSetting).order_by(SystemSetting.key.asc()).all()
    return {
        "items": [
            {
                "id": s.id,
                "key": s.key,
                "value": s.value,
                "description": s.description,
                "is_public": s.is_public,
            }
            for s in items
        ]
    }


@router.put("/settings/{key}")
def update_system_setting(
    key: str,
    payload: SettingUpdateRequest,
    actor: User = Depends(require_permissions("system:settings")),
    db: Session = Depends(get_db),
):
    """Update or create a system setting (Super Admin)."""
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        setting = SystemSetting(key=key, value=payload.value, description=payload.description)
        db.add(setting)
    else:
        setting.value = payload.value
        if payload.description is not None:
            setting.description = payload.description
    db.commit()
    db.refresh(setting)
    record_audit_log(
        db, actor_user=actor, action="system.setting_update", resource_type="system_setting", resource_id=key
    )
    return {"key": setting.key, "value": setting.value, "description": setting.description}
