"""Tests for JWT refresh token rotation and reuse detection."""

from fastapi.testclient import TestClient

from app.models.auth import User


def test_refresh_token_rotation_succeeds(client: TestClient, standard_user: User):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": standard_user.email, "password": "TestPass123!"},
    )
    assert login_res.status_code == 200
    old_refresh = login_res.json()["refresh_token"]

    refresh_res = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert refresh_res.status_code == 200
    new_refresh = refresh_res.json()["refresh_token"]
    assert new_refresh != old_refresh
    assert refresh_res.json()["access_token"]

    # Reusing the rotated token must fail and revoke the session
    reuse_res = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse_res.status_code == 401

    # Even the newly issued token in the compromised session is now revoked
    post_compromise = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert post_compromise.status_code == 401


def test_refresh_with_access_token_rejected(client: TestClient, standard_user: User):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": standard_user.email, "password": "TestPass123!"},
    )
    access = login_res.json()["access_token"]
    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": access})
    assert resp.status_code == 401
