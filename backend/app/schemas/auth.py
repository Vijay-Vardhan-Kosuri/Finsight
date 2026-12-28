"""Pydantic schemas for authentication, user profile, sessions, and RBAC."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    preferred_currency: str = Field(default="USD", min_length=3, max_length=3)
    timezone: str = Field(default="UTC", max_length=64)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v

    @field_validator("preferred_currency")
    @classmethod
    def normalize_currency(cls, v: str) -> str:
        return v.upper()


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class TokenRefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: str | None = None
    all_sessions: bool = False


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if not any(c.isupper() for c in v) or not any(c.islower() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain uppercase, lowercase, and numeric characters")
        return v


class VerifyEmailRequest(BaseModel):
    token: str = Field(..., min_length=10)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    preferred_currency: str | None = Field(default=None, min_length=3, max_length=3)
    timezone: str | None = Field(default=None, max_length=64)
    phone: str | None = Field(default=None, max_length=30)
    job_title: str | None = Field(default=None, max_length=100)


class RoleSummary(BaseModel):
    id: str
    name: str
    display_name: str
    description: str | None = None
    is_system: bool
    is_active: bool
    permissions: list[str] = []

    model_config = {"from_attributes": True}


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    is_active: bool
    is_verified: bool
    preferred_currency: str
    timezone: str
    phone: str | None = None
    job_title: str | None = None
    roles: list[str] = []
    permissions: list[str] = []
    last_login_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class SessionResponse(BaseModel):
    id: str
    session_id: str
    user_agent: str | None = None
    ip_address: str | None = None
    expires_at: datetime
    is_revoked: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminCreateUserRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    roles: list[str] = Field(default=["standard_user"])
    preferred_currency: str = Field(default="USD", min_length=3, max_length=3)
    is_verified: bool = True


class AdminUpdateUserRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    is_active: bool | None = None
    is_verified: bool | None = None
    preferred_currency: str | None = Field(default=None, min_length=3, max_length=3)
    roles: list[str] | None = None


class RoleCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=64, pattern="^[a-z][a-z0-9_]*$")
    display_name: str = Field(..., min_length=2, max_length=100)
    description: str | None = None
    permission_codes: list[str] = []


class RoleUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = None
    is_active: bool | None = None
    permission_codes: list[str] | None = None


class PermissionResponse(BaseModel):
    id: str
    code: str
    module: str
    description: str | None = None

    model_config = {"from_attributes": True}
