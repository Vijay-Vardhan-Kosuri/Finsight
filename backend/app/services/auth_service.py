"""Authentication, session management, and password lifecycle service."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
import uuid
import jwt
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from app.core.rbac import (
    ROLE_STANDARD_USER,
    get_user_roles_and_permissions,
    record_audit_log,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.auth import RefreshToken, Role, User, UserRole
from app.schemas.auth import (
    AuthTokenResponse,
    ProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)

settings = get_settings()


def build_user_response(db: Session, user: User) -> UserResponse:
    """Construct UserResponse enriched with resolved RBAC roles and permissions."""
    roles, perms = get_user_roles_and_permissions(db, user)
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_verified=user.is_verified,
        preferred_currency=user.preferred_currency,
        timezone=user.timezone,
        phone=user.phone,
        job_title=user.job_title,
        roles=sorted(roles),
        permissions=sorted(perms),
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


def register_user(
    db: Session,
    payload: UserRegisterRequest,
    ip_address: Optional[str] = None,
) -> Tuple[User, str]:
    """Register a new standard user and issue an email verification token."""
    normalized_email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise ConflictError("An account with this email already exists")

    verification_token = generate_secure_token(32)
    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
        is_verified=False,
        preferred_currency=payload.preferred_currency.upper(),
        timezone=payload.timezone,
        verification_token=hash_token(verification_token),
    )
    db.add(user)
    db.flush()

    default_role = db.query(Role).filter(Role.name == ROLE_STANDARD_USER).first()
    if default_role:
        db.add(UserRole(user_id=user.id, role_id=default_role.id))

    db.commit()
    db.refresh(user)

    record_audit_log(
        db,
        actor_user=user,
        action="auth.register",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
        details=f"Registered user {user.email}",
    )
    return user, verification_token


def _issue_session_tokens(
    db: Session,
    user: User,
    user_agent: Optional[str] = None,
    ip_address: Optional[str] = None,
    session_id: Optional[str] = None,
) -> AuthTokenResponse:
    """Create access & refresh tokens and persist refresh token record."""
    sid = session_id or str(uuid.uuid4())
    roles, perms = get_user_roles_and_permissions(db, user)
    access_token = create_access_token(
        subject=user.id,
        additional_claims={"email": user.email, "roles": sorted(roles)},
    )
    raw_refresh = create_refresh_token(subject=user.id, session_id=sid)

    rt_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        session_id=sid,
        user_agent=(user_agent or "")[:255] or None,
        ip_address=ip_address,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(rt_record)
    db.commit()

    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            is_active=user.is_active,
            is_verified=user.is_verified,
            preferred_currency=user.preferred_currency,
            timezone=user.timezone,
            phone=user.phone,
            job_title=user.job_title,
            roles=sorted(roles),
            permissions=sorted(perms),
            last_login_at=user.last_login_at,
            created_at=user.created_at,
        ),
    )


def login_user(
    db: Session,
    email: str,
    password: str,
    user_agent: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> AuthTokenResponse:
    """Authenticate user credentials and issue JWT session tokens."""
    normalized_email = email.lower().strip()
    user = (
        db.query(User)
        .filter(User.email == normalized_email, User.is_deleted.is_(False))
        .first()
    )
    if not user or not verify_password(password, user.hashed_password):
        record_audit_log(
            db,
            actor_user=user,
            action="auth.login_failed",
            resource_type="user",
            resource_id=user.id if user else None,
            status="failed",
            ip_address=ip_address,
            details=f"Failed login attempt for {normalized_email}",
        )
        raise AuthenticationError("Invalid email or password")

    if not user.is_active:
        raise AuthenticationError("Account is deactivated. Please contact an administrator.")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    tokens = _issue_session_tokens(db, user, user_agent=user_agent, ip_address=ip_address)
    record_audit_log(
        db,
        actor_user=user,
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip_address,
    )
    return tokens


def rotate_refresh_token(
    db: Session,
    raw_refresh_token: str,
    user_agent: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> AuthTokenResponse:
    """Validate and rotate refresh token, revoking the previous token."""
    try:
        payload = decode_token(raw_refresh_token, expected_type="refresh")
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Refresh token has expired", code="REFRESH_EXPIRED") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid refresh token", code="INVALID_REFRESH_TOKEN") from exc

    token_digest = hash_token(raw_refresh_token)
    stored = db.query(RefreshToken).filter(RefreshToken.token_hash == token_digest).first()
    if not stored:
        raise AuthenticationError("Refresh token not recognized")

    if stored.is_revoked:
        # Reuse detection: revoke all active tokens in this session
        db.query(RefreshToken).filter(
            RefreshToken.user_id == stored.user_id,
            RefreshToken.session_id == stored.session_id,
            RefreshToken.is_revoked.is_(False),
        ).update({"is_revoked": True, "revoked_at": datetime.now(timezone.utc)})
        db.commit()
        raise AuthenticationError("Refresh token has already been used or revoked")

    now = datetime.now(timezone.utc)
    expires_at = stored.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        raise AuthenticationError("Refresh token has expired")

    user = db.query(User).filter(User.id == payload.get("sub"), User.is_deleted.is_(False)).first()
    if not user or not user.is_active:
        raise AuthenticationError("User account is inactive")

    stored.is_revoked = True
    stored.revoked_at = now
    db.commit()

    return _issue_session_tokens(
        db,
        user,
        user_agent=user_agent,
        ip_address=ip_address,
        session_id=stored.session_id,
    )


def logout_user(
    db: Session,
    user: User,
    raw_refresh_token: Optional[str] = None,
    all_sessions: bool = False,
    ip_address: Optional[str] = None,
) -> int:
    """Revoke current session refresh token or all active sessions for the user."""
    now = datetime.now(timezone.utc)
    revoked_count = 0
    if all_sessions:
        revoked_count = (
            db.query(RefreshToken)
            .filter(RefreshToken.user_id == user.id, RefreshToken.is_revoked.is_(False))
            .update({"is_revoked": True, "revoked_at": now})
        )
    elif raw_refresh_token:
        digest = hash_token(raw_refresh_token)
        revoked_count = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.token_hash == digest,
                RefreshToken.is_revoked.is_(False),
            )
            .update({"is_revoked": True, "revoked_at": now})
        )
    db.commit()
    record_audit_log(
        db,
        actor_user=user,
        action="auth.logout",
        resource_type="session",
        ip_address=ip_address,
        details=f"Revoked {revoked_count} session(s)",
    )
    return revoked_count


def initiate_forgot_password(db: Session, email: str) -> Optional[str]:
    """Generate a password reset token for an existing user."""
    user = db.query(User).filter(User.email == email.lower().strip(), User.is_deleted.is_(False)).first()
    if not user:
        return None
    raw_token = generate_secure_token(32)
    user.reset_token = hash_token(raw_token)
    user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    db.commit()
    record_audit_log(
        db,
        actor_user=user,
        action="auth.forgot_password",
        resource_type="user",
        resource_id=user.id,
    )
    return raw_token


def reset_password(db: Session, raw_token: str, new_password: str) -> User:
    """Validate reset token, update password, and revoke existing refresh tokens."""
    digest = hash_token(raw_token)
    user = db.query(User).filter(User.reset_token == digest, User.is_deleted.is_(False)).first()
    if not user or not user.reset_token_expires_at:
        raise ValidationError("Invalid or expired password reset token")

    expires_at = user.reset_token_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise ValidationError("Password reset token has expired")

    user.hashed_password = hash_password(new_password)
    user.reset_token = None
    user.reset_token_expires_at = None
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id, RefreshToken.is_revoked.is_(False)
    ).update({"is_revoked": True, "revoked_at": datetime.now(timezone.utc)})
    db.commit()
    db.refresh(user)
    record_audit_log(
        db,
        actor_user=user,
        action="auth.password_reset",
        resource_type="user",
        resource_id=user.id,
    )
    return user


def verify_email_token(db: Session, raw_token: str) -> User:
    """Verify user email address using verification token."""
    digest = hash_token(raw_token)
    user = db.query(User).filter(User.verification_token == digest, User.is_deleted.is_(False)).first()
    if not user:
        raise ValidationError("Invalid email verification token")
    user.is_verified = True
    user.verification_token = None
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    """Change password after verifying the current password."""
    if not verify_password(current_password, user.hashed_password):
        raise AuthenticationError("Current password is incorrect")
    user.hashed_password = hash_password(new_password)
    db.commit()
    record_audit_log(
        db,
        actor_user=user,
        action="auth.password_changed",
        resource_type="user",
        resource_id=user.id,
    )


def update_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> User:
    """Update authenticated user's profile fields."""
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferred_currency is not None:
        user.preferred_currency = payload.preferred_currency.upper()
    if payload.timezone is not None:
        user.timezone = payload.timezone
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.job_title is not None:
        user.job_title = payload.job_title
    db.commit()
    db.refresh(user)
    return user


def list_user_sessions(db: Session, user: User) -> List[RefreshToken]:
    """Return active and recent sessions for the user."""
    return (
        db.query(RefreshToken)
        .filter(RefreshToken.user_id == user.id)
        .order_by(RefreshToken.created_at.desc())
        .limit(25)
        .all()
    )


def revoke_session(db: Session, user: User, session_record_id: str) -> None:
    """Revoke a specific refresh token session belonging to the user."""
    session_obj = (
        db.query(RefreshToken)
        .filter(RefreshToken.id == session_record_id, RefreshToken.user_id == user.id)
        .first()
    )
    if not session_obj:
        raise NotFoundError("Session", session_record_id)
    session_obj.is_revoked = True
    session_obj.revoked_at = datetime.now(timezone.utc)
    db.commit()


def deactivate_own_account(db: Session, user: User) -> None:
    """Deactivate the authenticated user's account and revoke all sessions."""
    user.is_active = False
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id, RefreshToken.is_revoked.is_(False)
    ).update({"is_revoked": True, "revoked_at": datetime.now(timezone.utc)})
    db.commit()
    record_audit_log(
        db,
        actor_user=user,
        action="user.self_deactivate",
        resource_type="user",
        resource_id=user.id,
    )
