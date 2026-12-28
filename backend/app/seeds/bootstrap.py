"""Idempotent bootstrap utility for RBAC roles, permissions, default categories, and Super Admin."""

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rbac import ALL_PERMISSIONS, ROLE_DEFINITIONS, ROLE_SUPER_ADMIN
from app.core.security import hash_password
from app.models.auth import Permission, Role, RolePermission, User, UserRole
from app.models.finance import ExpenseCategory, IncomeCategory
from app.models.system import SystemSetting

DEFAULT_EXPENSE_CATEGORIES = [
    {"name": "Food", "slug": "food", "color": "#f97316", "icon": "utensils"},
    {"name": "Transportation", "slug": "transportation", "color": "#3b82f6", "icon": "car"},
    {"name": "Housing", "slug": "housing", "color": "#8b5cf6", "icon": "home"},
    {"name": "Healthcare", "slug": "healthcare", "color": "#ef4444", "icon": "heart-pulse"},
    {"name": "Education", "slug": "education", "color": "#06b6d4", "icon": "graduation-cap"},
    {"name": "Shopping", "slug": "shopping", "color": "#ec4899", "icon": "shopping-bag"},
    {"name": "Entertainment", "slug": "entertainment", "color": "#eab308", "icon": "film"},
    {"name": "Utilities", "slug": "utilities", "color": "#14b8a6", "icon": "zap"},
    {"name": "Other", "slug": "other", "color": "#64748b", "icon": "tag"},
]

DEFAULT_INCOME_CATEGORIES = [
    {"name": "Salary", "slug": "salary", "color": "#10b981", "icon": "briefcase"},
    {"name": "Freelance", "slug": "freelance", "color": "#0ea5e9", "icon": "laptop"},
    {"name": "Business", "slug": "business", "color": "#6366f1", "icon": "building"},
    {"name": "Interest", "slug": "interest", "color": "#14b8a6", "icon": "percent"},
    {"name": "Rental", "slug": "rental", "color": "#f59e0b", "icon": "key"},
    {"name": "Other", "slug": "other", "color": "#64748b", "icon": "wallet"},
]

DEFAULT_SYSTEM_SETTINGS = [
    {"key": "app_name", "value": "FinSight", "description": "Platform display name", "is_public": True},
    {"key": "default_currency", "value": "USD", "description": "Default platform currency", "is_public": True},
    {"key": "registration_enabled", "value": "true", "description": "Allow self-service registration", "is_public": True},
    {"key": "max_upload_mb", "value": "10", "description": "Maximum attachment upload size in MB", "is_public": False},
]


def bootstrap_system(db: Session) -> User:
    """Seed RBAC permissions, roles, default categories, settings, and Super Admin."""
    settings = get_settings()

    # 1. Permissions
    perm_map = {}
    for p_def in ALL_PERMISSIONS:
        perm = db.query(Permission).filter(Permission.code == p_def["code"]).first()
        if not perm:
            perm = Permission(**p_def)
            db.add(perm)
            db.flush()
        perm_map[perm.code] = perm

    # 2. Roles & RolePermissions
    role_map = {}
    for role_name, r_def in ROLE_DEFINITIONS.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(
                name=role_name,
                display_name=str(r_def["display_name"]),
                description=str(r_def["description"]),
                is_system=bool(r_def["is_system"]),
                is_active=True,
            )
            db.add(role)
            db.flush()
        role_map[role_name] = role

        existing_perm_ids = {
            rp.permission_id
            for rp in db.query(RolePermission).filter(RolePermission.role_id == role.id).all()
        }
        for code in r_def["permissions"]:  # type: ignore[attr-defined]
            perm = perm_map.get(code)
            if perm and perm.id not in existing_perm_ids:
                db.add(RolePermission(role_id=role.id, permission_id=perm.id))

    # 3. Expense & Income Categories
    for cat in DEFAULT_EXPENSE_CATEGORIES:
        if not db.query(ExpenseCategory).filter(
            ExpenseCategory.user_id.is_(None), ExpenseCategory.name == cat["name"]
        ).first():
            db.add(ExpenseCategory(user_id=None, is_system=True, **cat))

    for cat in DEFAULT_INCOME_CATEGORIES:
        if not db.query(IncomeCategory).filter(
            IncomeCategory.user_id.is_(None), IncomeCategory.name == cat["name"]
        ).first():
            db.add(IncomeCategory(user_id=None, is_system=True, **cat))

    # 4. System Settings
    for s in DEFAULT_SYSTEM_SETTINGS:
        if not db.query(SystemSetting).filter(SystemSetting.key == s["key"]).first():
            db.add(SystemSetting(**s))

    # 5. Super Admin Bootstrap User
    admin_email = settings.BOOTSTRAP_ADMIN_EMAIL.lower().strip()
    admin_user = db.query(User).filter(User.email == admin_email).first()
    if not admin_user:
        admin_user = User(
            email=admin_email,
            full_name=settings.BOOTSTRAP_ADMIN_NAME,
            hashed_password=hash_password(settings.BOOTSTRAP_ADMIN_PASSWORD),
            is_active=True,
            is_verified=True,
            preferred_currency=settings.DEFAULT_CURRENCY,
            timezone="UTC",
        )
        db.add(admin_user)
        db.flush()

    super_admin_role = role_map[ROLE_SUPER_ADMIN]
    has_role = (
        db.query(UserRole)
        .filter(UserRole.user_id == admin_user.id, UserRole.role_id == super_admin_role.id)
        .first()
    )
    if not has_role:
        db.add(UserRole(user_id=admin_user.id, role_id=super_admin_role.id))

    db.commit()
    db.refresh(admin_user)
    return admin_user
