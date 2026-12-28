"""Centralized Role-Based Access Control (RBAC) architecture and FastAPI dependencies."""

from typing import Callable, Dict, Iterable, List, Optional, Set
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import decode_token
from app.models.auth import Permission, Role, RolePermission, User, UserRole
from app.models.organization import OrganizationMembership
from app.models.system import AuditLog

bearer_scheme = HTTPBearer(auto_error=False)

# Canonical RBAC Role Names
ROLE_SUPER_ADMIN = "super_admin"
ROLE_ADMIN = "admin"
ROLE_FINANCIAL_MANAGER = "financial_manager"
ROLE_ANALYST = "analyst"
ROLE_STANDARD_USER = "standard_user"

ALL_PERMISSIONS: List[Dict[str, str]] = [
    {"code": "users:read", "module": "users", "description": "View user accounts"},
    {"code": "users:write", "module": "users", "description": "Create and update user accounts"},
    {"code": "users:delete", "module": "users", "description": "Deactivate or delete user accounts"},
    {"code": "roles:read", "module": "rbac", "description": "View roles and permissions"},
    {"code": "roles:manage", "module": "rbac", "description": "Create, update, assign, and revoke roles"},
    {"code": "audit:read", "module": "audit", "description": "Access system audit logs"},
    {"code": "system:settings", "module": "system", "description": "Configure system-level settings"},
    {"code": "system:health", "module": "system", "description": "Monitor detailed system health"},
    {"code": "organizations:read", "module": "organizations", "description": "View organizations"},
    {"code": "organizations:manage", "module": "organizations", "description": "Manage organizations and members"},
    {"code": "accounts:read", "module": "accounts", "description": "View financial accounts"},
    {"code": "accounts:manage", "module": "accounts", "description": "Create, update, and delete financial accounts"},
    {"code": "transactions:read", "module": "transactions", "description": "View transactions"},
    {"code": "transactions:write", "module": "transactions", "description": "Create and edit transactions"},
    {"code": "transactions:delete", "module": "transactions", "description": "Delete transactions"},
    {"code": "expenses:manage", "module": "expenses", "description": "Manage expenses and categories"},
    {"code": "income:manage", "module": "income", "description": "Manage income records and categories"},
    {"code": "investments:read", "module": "investments", "description": "View investment portfolio"},
    {"code": "investments:manage", "module": "investments", "description": "Manage investments and holdings"},
    {"code": "budgets:read", "module": "budgets", "description": "View budgets"},
    {"code": "budgets:manage", "module": "budgets", "description": "Create, update, and delete budgets"},
    {"code": "goals:read", "module": "goals", "description": "View financial goals"},
    {"code": "goals:manage", "module": "goals", "description": "Create, update, and contribute to goals"},
    {"code": "analytics:read", "module": "analytics", "description": "Access financial and cash-flow analytics"},
    {"code": "reports:read", "module": "reports", "description": "View generated reports"},
    {"code": "reports:export", "module": "reports", "description": "Generate and export CSV/Excel/PDF reports"},
]

ROLE_DEFINITIONS: Dict[str, Dict[str, object]] = {
    ROLE_SUPER_ADMIN: {
        "display_name": "Super Admin",
        "description": "Highest application-level authority across all users, roles, settings, and audit logs.",
        "is_system": True,
        "permissions": [p["code"] for p in ALL_PERMISSIONS],
    },
    ROLE_ADMIN: {
        "display_name": "Admin",
        "description": "Manage authorized users, monitor activity, and review reports within authorized scope.",
        "is_system": True,
        "permissions": [
            "users:read",
            "users:write",
            "roles:read",
            "audit:read",
            "system:health",
            "organizations:read",
            "organizations:manage",
            "accounts:read",
            "transactions:read",
            "investments:read",
            "budgets:read",
            "goals:read",
            "analytics:read",
            "reports:read",
            "reports:export",
        ],
    },
    ROLE_FINANCIAL_MANAGER: {
        "display_name": "Financial Manager",
        "description": "Manage financial records, budgets, and reports for assigned accounts or organizations.",
        "is_system": True,
        "permissions": [
            "organizations:read",
            "accounts:read",
            "accounts:manage",
            "transactions:read",
            "transactions:write",
            "transactions:delete",
            "expenses:manage",
            "income:manage",
            "investments:read",
            "investments:manage",
            "budgets:read",
            "budgets:manage",
            "goals:read",
            "goals:manage",
            "analytics:read",
            "reports:read",
            "reports:export",
        ],
    },
    ROLE_ANALYST: {
        "display_name": "Analyst",
        "description": "Read-only access to authorized financial records, analytics, and report generation.",
        "is_system": True,
        "permissions": [
            "organizations:read",
            "accounts:read",
            "transactions:read",
            "investments:read",
            "budgets:read",
            "goals:read",
            "analytics:read",
            "reports:read",
            "reports:export",
        ],
    },
    ROLE_STANDARD_USER: {
        "display_name": "Standard User",
        "description": "Manage personal financial records, expenses, income, investments, budgets, and goals.",
        "is_system": True,
        "permissions": [
            "accounts:read",
            "accounts:manage",
            "transactions:read",
            "transactions:write",
            "transactions:delete",
            "expenses:manage",
            "income:manage",
            "investments:read",
            "investments:manage",
            "budgets:read",
            "budgets:manage",
            "goals:read",
            "goals:manage",
            "analytics:read",
            "reports:read",
            "reports:export",
        ],
    },
}


def get_user_roles_and_permissions(db: Session, user: User) -> tuple[Set[str], Set[str]]:
    """Return active role names and permission codes for a user."""
    user_roles = (
        db.query(UserRole)
        .join(Role, UserRole.role_id == Role.id)
        .options(
            joinedload(UserRole.role)
            .joinedload(Role.role_permissions)
            .joinedload(RolePermission.permission)
        )
        .filter(UserRole.user_id == user.id, Role.is_active.is_(True))
        .all()
    )
    role_names: Set[str] = set()
    perm_codes: Set[str] = set()
    for ur in user_roles:
        role_names.add(ur.role.name)
        for rp in ur.role.role_permissions:
            perm_codes.add(rp.permission.code)
    return role_names, perm_codes


def record_audit_log(
    db: Session,
    *,
    actor_user: Optional[User],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    status: str = "success",
    ip_address: Optional[str] = None,
    details: Optional[str] = None,
) -> AuditLog:
    """Persist an immutable audit log entry."""
    entry = AuditLog(
        actor_user_id=actor_user.id if actor_user else None,
        actor_email=actor_user.email if actor_user else None,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id else None,
        status=status,
        ip_address=ip_address,
        details=details,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate Bearer JWT access token and return active User."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Missing authentication credentials")
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Access token has expired", code="TOKEN_EXPIRED") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token", code="INVALID_TOKEN") from exc

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Token subject missing")

    user = (
        db.query(User)
        .filter(User.id == user_id, User.is_deleted.is_(False))
        .first()
    )
    if not user:
        raise AuthenticationError("User account not found")
    if not user.is_active:
        raise AuthenticationError("User account is deactivated", code="ACCOUNT_DEACTIVATED")
    return user


def require_permissions(*required_perms: str) -> Callable:
    """FastAPI dependency enforcing that the authenticated user holds all listed permissions."""

    def _dependency(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        roles, perms = get_user_roles_and_permissions(db, current_user)
        if ROLE_SUPER_ADMIN in roles:
            return current_user
        missing = [p for p in required_perms if p not in perms]
        if missing:
            record_audit_log(
                db,
                actor_user=current_user,
                action="authorization.denied",
                resource_type="endpoint",
                resource_id=request.url.path,
                status="denied",
                ip_address=request.client.host if request.client else None,
                details=f"Missing permissions: {', '.join(missing)}",
            )
            raise AuthorizationError(
                f"Insufficient permissions. Required: {', '.join(missing)}"
            )
        return current_user

    return _dependency


def require_roles(*allowed_roles: str) -> Callable:
    """FastAPI dependency enforcing that the user holds at least one of the allowed roles."""

    def _dependency(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        roles, _ = get_user_roles_and_permissions(db, current_user)
        if ROLE_SUPER_ADMIN in roles:
            return current_user
        if not any(r in roles for r in allowed_roles):
            record_audit_log(
                db,
                actor_user=current_user,
                action="authorization.role_denied",
                resource_type="endpoint",
                resource_id=request.url.path,
                status="denied",
                ip_address=request.client.host if request.client else None,
                details=f"Required one of roles: {', '.join(allowed_roles)}",
            )
            raise AuthorizationError(
                f"Role restriction: requires one of {', '.join(allowed_roles)}"
            )
        return current_user

    return _dependency


def verify_resource_access(
    db: Session,
    current_user: User,
    resource_user_id: str,
    resource_org_id: Optional[str] = None,
    require_write: bool = False,
) -> None:
    """Enforce resource ownership or organization-level authorization."""
    if resource_user_id == current_user.id:
        return

    roles, _ = get_user_roles_and_permissions(db, current_user)
    if ROLE_SUPER_ADMIN in roles:
        return

    if ROLE_ADMIN in roles and not require_write:
        return

    if resource_org_id:
        membership = (
            db.query(OrganizationMembership)
            .filter(
                OrganizationMembership.organization_id == resource_org_id,
                OrganizationMembership.user_id == current_user.id,
                OrganizationMembership.is_active.is_(True),
            )
            .first()
        )
        if membership:
            if not require_write:
                return
            if membership.org_role in ("owner", "financial_manager"):
                return

    raise AuthorizationError("You are not authorized to access this financial resource")
