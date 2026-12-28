"""Tests for password reset, change password, email verification, and session revocation."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_forgot_and_reset_password_flow(client: TestClient, standard_user: User):
    fp = client.post("/api/v1/auth/forgot-password", json={"email": standard_user.email})
    assert fp.status_code == 200
    token = fp.json()["reset_token"]
    assert token

    rp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "NewStrongPass99"},
    )
    assert rp.status_code == 200

    # Old password fails, new password succeeds
    assert client.post("/api/v1/auth/login", json={"email": standard_user.email, "password": "TestPass123!"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": standard_user.email, "password": "NewStrongPass99"}).status_code == 200


def test_change_password_and_profile_update(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    prof = client.put(
        "/api/v1/auth/profile",
        headers=headers,
        json={"full_name": "Updated Name", "preferred_currency": "GBP", "job_title": "Controller"},
    )
    assert prof.status_code == 200
    assert prof.json()["full_name"] == "Updated Name"
    assert prof.json()["preferred_currency"] == "GBP"

    bad_cp = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "WrongPass1!", "new_password": "BetterPass123!"},
    )
    assert bad_cp.status_code == 401

    good_cp = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "TestPass123!", "new_password": "BetterPass123!"},
    )
    assert good_cp.status_code == 200


def test_session_listing_and_logout_all(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    sessions = client.get("/api/v1/auth/sessions", headers=headers)
    assert sessions.status_code == 200
    assert len(sessions.json()) >= 1

    logout_res = client.post("/api/v1/auth/logout", headers=headers, json={"all_sessions": True})
    assert logout_res.status_code == 200
    assert logout_res.json()["revoked_sessions"] >= 1
