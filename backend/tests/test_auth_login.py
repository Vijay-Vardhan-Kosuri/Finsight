"""Tests for login, invalid credentials, inactive accounts, and audit logging."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.auth import User
from app.models.system import AuditLog


def test_login_success(client: TestClient, standard_user: User):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": standard_user.email, "password": "TestPass123!"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == standard_user.email


def test_login_wrong_password_rejected(client: TestClient, standard_user: User, db_session: Session):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": standard_user.email, "password": "WrongPassword99"},
    )
    assert resp.status_code == 401
    audit = db_session.query(AuditLog).filter(AuditLog.action == "auth.login_failed").first()
    assert audit is not None
    assert audit.status == "failed"


def test_login_unknown_email_rejected(client: TestClient):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "TestPass123!"},
    )
    assert resp.status_code == 401


def test_login_deactivated_user_rejected(client: TestClient, standard_user: User, db_session: Session):
    standard_user.is_active = False
    db_session.commit()
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": standard_user.email, "password": "TestPass123!"},
    )
    assert resp.status_code == 401
    assert "deactivated" in resp.json()["error"]["message"].lower()
