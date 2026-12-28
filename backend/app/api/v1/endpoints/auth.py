"""Authentication, profile, and session management endpoints."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import get_current_user
from app.models.auth import User
from app.schemas.auth import (
    AuthTokenResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LogoutRequest,
    ProfileUpdateRequest,
    ResetPasswordRequest,
    SessionResponse,
    TokenRefreshRequest,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    VerifyEmailRequest,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Register a new standard user account."""
    user, verification_token = auth_service.register_user(
        db,
        payload,
        ip_address=request.client.host if request.client else None,
    )
    return {
        "message": "Registration successful. Please verify your email.",
        "user": auth_service.build_user_response(db, user),
        "verification_token": verification_token,
    }


@router.post("/login", response_model=AuthTokenResponse)
def login(
    payload: UserLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Authenticate credentials and issue access + refresh JWT tokens."""
    return auth_service.login_user(
        db,
        email=payload.email,
        password=payload.password,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh_tokens(
    payload: TokenRefreshRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Rotate a valid refresh token for a fresh access/refresh token pair."""
    return auth_service.rotate_refresh_token(
        db,
        raw_refresh_token=payload.refresh_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )


@router.post("/logout")
def logout(
    payload: LogoutRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke current or all active refresh token sessions."""
    revoked = auth_service.logout_user(
        db,
        current_user,
        raw_refresh_token=payload.refresh_token,
        all_sessions=payload.all_sessions,
        ip_address=request.client.host if request.client else None,
    )
    return {"message": "Logged out successfully", "revoked_sessions": revoked}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Initiate password reset flow."""
    token = auth_service.initiate_forgot_password(db, payload.email)
    return {
        "message": "If an account exists for this email, a reset token has been issued.",
        "reset_token": token,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Reset password using a valid reset token."""
    auth_service.reset_password(db, payload.token, payload.new_password)
    return {"message": "Password has been reset successfully"}


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    """Verify email address with verification token."""
    user = auth_service.verify_email_token(db, payload.token)
    return {"message": "Email verified successfully", "user": auth_service.build_user_response(db, user)}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get authenticated user's profile, roles, and permissions."""
    return auth_service.build_user_response(db, current_user)


@router.put("/profile", response_model=UserResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update authenticated user's profile."""
    updated = auth_service.update_profile(db, current_user, payload)
    return auth_service.build_user_response(db, updated)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change authenticated user's password."""
    auth_service.change_password(db, current_user, payload.current_password, payload.new_password)
    return {"message": "Password updated successfully"}


@router.get("/sessions", response_model=list[SessionResponse])
def get_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List recent and active sessions for the current user."""
    return auth_service.list_user_sessions(db, current_user)


@router.delete("/sessions/{session_record_id}")
def revoke_session(
    session_record_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke a specific session."""
    auth_service.revoke_session(db, current_user, session_record_id)
    return {"message": "Session revoked"}


@router.post("/deactivate")
def deactivate_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Deactivate the authenticated user's own account."""
    auth_service.deactivate_own_account(db, current_user)
    return {"message": "Account deactivated"}
