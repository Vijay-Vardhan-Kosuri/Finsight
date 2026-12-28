"""Shared Pytest fixtures for FinSight backend unit, integration, and RBAC tests."""

import os
import sys
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

os.environ["APP_ENV"] = "test"
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.database import Base, get_db
from app.core.rbac import (
    ROLE_ADMIN,
    ROLE_ANALYST,
    ROLE_FINANCIAL_MANAGER,
    ROLE_STANDARD_USER,
    ROLE_SUPER_ADMIN,
)
from app.core.security import hash_password
from app.main import app
from app.models.auth import Role, User, UserRole
from app.seeds.bootstrap import bootstrap_system

TEST_DB_URL = os.environ.get("DATABASE_URL", "sqlite:///./test_finsight.db")
IS_SQLITE = TEST_DB_URL.startswith("sqlite")
test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
)


if IS_SQLITE:
    @event.listens_for(test_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """Create a fresh database schema and bootstrapped RBAC roles for each test."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    bootstrap_system(db)
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the isolated test DB session."""
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def create_user_with_role(
    db: Session,
    email: str,
    role_name: str,
    password: str = "TestPass123!",
    full_name: str = "Test User",
) -> User:
    """Helper to create an active verified user with a specific RBAC role."""
    user = User(
        email=email.lower(),
        full_name=full_name,
        hashed_password=hash_password(password),
        is_active=True,
        is_verified=True,
        preferred_currency="USD",
    )
    db.add(user)
    db.flush()
    role = db.query(Role).filter(Role.name == role_name).first()
    if role:
        db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    db.refresh(user)
    return user


def get_auth_headers(client: TestClient, email: str, password: str = "TestPass123!") -> dict[str, str]:
    """Log in via /api/v1/auth/login and return Authorization header dict."""
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def standard_user(db_session: Session) -> User:
    return create_user_with_role(db_session, "standard@example.com", ROLE_STANDARD_USER, full_name="Standard User")


@pytest.fixture()
def analyst_user(db_session: Session) -> User:
    return create_user_with_role(db_session, "analyst@example.com", ROLE_ANALYST, full_name="Analyst User")


@pytest.fixture()
def manager_user(db_session: Session) -> User:
    return create_user_with_role(db_session, "manager@example.com", ROLE_FINANCIAL_MANAGER, full_name="Manager User")


@pytest.fixture()
def admin_user(db_session: Session) -> User:
    return create_user_with_role(db_session, "admin@example.com", ROLE_ADMIN, full_name="Admin User")


@pytest.fixture()
def super_admin_user(db_session: Session) -> User:
    return create_user_with_role(db_session, "superadmin@example.com", ROLE_SUPER_ADMIN, full_name="Super Admin User")
