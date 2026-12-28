"""RBAC user, role, and permission management service."""

from typing import List, Optional
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError, ValidationError
from app.core.rbac import (
    ROLE_SUPER_ADMIN,
    get_user_roles_and_permissions,
    record_audit_log,
)
from app.core.security import hash_password
from app.models.auth import Permission, Role, RolePermission, User, UserRole
from app.schemas.auth import (
    AdminCreateUserRequest,
    AdminUpdateUserRequest,
    RoleCreateRequest,
    RoleSummary,
    RoleUpdateRequest,
    UserResponse,
)
from app.services.auth_service import build_user_response


def list_users(db: Session, search: Optional[str] = None, skip: int = 0, limit: int = 50) -> tuple[List[UserResponse], int]:
    """List users with optional search filter and pagination."""
    query = db.query(User).filter(User.is_deleted.is_(False))
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter((User.email.ilike(pattern)) | (User.full_name.ilike(pattern)))
    total = query.count()
    users = query.order_by(User.created_at.desc()).offset(skip).limit(limit).all()
    return [build_user_response(db, u) for u in users], total


def admin_create_user(db: Session, actor: User, payload: AdminCreateUserRequest) -> UserResponse:
    """Create a user with specified roles (Admins cannot assign Super Admin)."""
    actor_roles, _ = get_user_roles_and_permissions(db, actor)
    if ROLE_SUPER_ADMIN in payload.roles and ROLE_SUPER_ADMIN not in actor_roles:
        raise AuthorizationError("Only Super Admin can assign the Super Admin role")

    normalized_email = payload.email.lower().strip()
    if db.query(User).filter(User.email == normalized_email).first():
        raise ConflictError("Email already registered")

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
        is_verified=payload.is_verified,
        preferred_currency=payload.preferred_currency.upper(),
    )
    db.add(user)
    db.flush()

    roles = db.query(Role).filter(Role.name.in_(payload.roles), Role.is_active.is_(True)).all()
    if not roles:
        raise ValidationError("At least one valid active role must be specified")
    for role in roles:
        db.add(UserRole(user_id=user.id, role_id=role.id, assigned_by=actor.id))

    db.commit()
    db.refresh(user)
    record_audit_log(
        db,
        actor_user=actor,
        action="admin.user_create",
        resource_type="user",
        resource_id=user.id,
        details=f"Created user {user.email} with roles {[r.name for r in roles]}",
    )
    return build_user_response(db, user)


def admin_update_user(
    db: Session, actor: User, target_user_id: str, payload: AdminUpdateUserRequest
) -> UserResponse:
    """Update user properties or role assignments, preventing Admin from modifying Super Admin."""
    target = db.query(User).filter(User.id == target_user_id, User.is_deleted.is_(False)).first()
    if not target:
        raise NotFoundError("User", target_user_id)

    actor_roles, _ = get_user_roles_and_permissions(db, actor)
    target_roles, _ = get_user_roles_and_permissions(db, target)

    if ROLE_SUPER_ADMIN in target_roles and ROLE_SUPER_ADMIN not in actor_roles:
        raise AuthorizationError("Admin cannot modify a Super Admin user")

    if payload.full_name is not None:
        target.full_name = payload.full_name.strip()
    if payload.is_active is not None:
        target.is_active = payload.is_active
    if payload.is_verified is not None:
        target.is_verified = payload.is_verified
    if payload.preferred_currency is not None:
        target.preferred_currency = payload.preferred_currency.upper()

    if payload.roles is not None:
        if ROLE_SUPER_ADMIN in payload.roles and ROLE_SUPER_ADMIN not in actor_roles:
            raise AuthorizationError("Only Super Admin can assign the Super Admin role")
        roles = db.query(Role).filter(Role.name.in_(payload.roles), Role.is_active.is_(True)).all()
        if not roles:
            raise ValidationError("At least one valid role is required")
        db.query(UserRole).filter(UserRole.user_id == target.id).delete()
        for role in roles:
            db.add(UserRole(user_id=target.id, role_id=role.id, assigned_by=actor.id))

    db.commit()
    db.refresh(target)
    record_audit_log(
        db,
        actor_user=actor,
        action="admin.user_update",
        resource_type="user",
        resource_id=target.id,
        details=f"Updated user {target.email}",
    )
    return build_user_response(db, target)


def list_roles(db: Session) -> List[RoleSummary]:
    """List all roles with their assigned permission codes."""
    roles = db.query(Role).order_by(Role.name.asc()).all()
    result: List[RoleSummary] = []
    for role in roles:
        perm_codes = sorted(rp.permission.code for rp in role.role_permissions)
        result.append(
            RoleSummary(
                id=role.id,
                name=role.name,
                display_name=role.display_name,
                description=role.description,
                is_system=role.is_system,
                is_active=role.is_active,
                permissions=perm_codes,
            )
        )
    return result


def create_role(db: Session, actor: User, payload: RoleCreateRequest) -> RoleSummary:
    """Create a custom RBAC role."""
    if db.query(Role).filter(Role.name == payload.name).first():
        raise ConflictError(f"Role '{payload.name}' already exists")

    role = Role(
        name=payload.name,
        display_name=payload.display_name,
        description=payload.description,
        is_system=False,
        is_active=True,
    )
    db.add(role)
    db.flush()

    if payload.permission_codes:
        perms = db.query(Permission).filter(Permission.code.in_(payload.permission_codes)).all()
        for perm in perms:
            db.add(RolePermission(role_id=role.id, permission_id=perm.id))

    db.commit()
    db.refresh(role)
    record_audit_log(
        db,
        actor_user=actor,
        action="rbac.role_create",
        resource_type="role",
        resource_id=role.id,
        details=f"Created role {role.name}",
    )
    return RoleSummary(
        id=role.id,
        name=role.name,
        display_name=role.display_name,
        description=role.description,
        is_system=role.is_system,
        is_active=role.is_active,
        permissions=sorted(rp.permission.code for rp in role.role_permissions),
    )


def update_role(db: Session, actor: User, role_id: str, payload: RoleUpdateRequest) -> RoleSummary:
    """Update role metadata or permissions."""
    role = db.query(Role).filter(Role.id == role_id).first()
    if not role:
        raise NotFoundError("Role", role_id)

    if payload.display_name is not None:
        role.display_name = payload.display_name
    if payload.description is not None:
        role.description = payload.description
    if payload.is_active is not None:
        if role.name == ROLE_SUPER_ADMIN and not payload.is_active:
            raise ValidationError("Super Admin role cannot be disabled")
        role.is_active = payload.is_active

    if payload.permission_codes is not None:
        if role.name == ROLE_SUPER_ADMIN:
            raise ValidationError("Super Admin permissions cannot be restricted")
        db.query(RolePermission).filter(RolePermission.role_id == role.id).delete()
        perms = db.query(Permission).filter(Permission.code.in_(payload.permission_codes)).all()
        for perm in perms:
            db.add(RolePermission(role_id=role.id, permission_id=perm.id))

    db.commit()
    db.refresh(role)
    record_audit_log(
        db,
        actor_user=actor,
        action="rbac.role_update",
        resource_type="role",
        resource_id=role.id,
        details=f"Updated role {role.name}",
    )
    return RoleSummary(
        id=role.id,
        name=role.name,
        display_name=role.display_name,
        description=role.description,
        is_system=role.is_system,
        is_active=role.is_active,
        permissions=sorted(rp.permission.code for rp in role.role_permissions),
    )


def delete_role(db: Session, actor: User, role_id: str) -> None:
    """Delete a non-system custom role."""
    role = db.query(Role).filter(Role.id == role_id).first()
    if not role:
        raise NotFoundError("Role", role_id)
    if role.is_system:
        raise ValidationError("System roles cannot be deleted")
    db.delete(role)
    db.commit()
    record_audit_log(
        db,
        actor_user=actor,
        action="rbac.role_delete",
        resource_type="role",
        resource_id=role_id,
        details=f"Deleted role {role.name}",
    )
