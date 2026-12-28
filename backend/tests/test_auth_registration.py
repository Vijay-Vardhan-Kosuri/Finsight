"""Tests for user registration, validation, and duplicate prevention."""

from fastapi.testclient import TestClient


def test_register_success(client: TestClient):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "full_name": "New FinSight User",
            "password": "SecurePass123",
            "preferred_currency": "eur",
            "timezone": "Europe/Berlin",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "newuser@example.com"
    assert data["user"]["preferred_currency"] == "EUR"
    assert "standard_user" in data["user"]["roles"]
    assert data["user"]["is_verified"] is False
    assert len(data["verification_token"]) >= 16


def test_register_duplicate_email_rejected(client: TestClient):
    payload = {
        "email": "dup@example.com",
        "full_name": "First User",
        "password": "SecurePass123",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    resp2 = client.post("/api/v1/auth/register", json=payload)
    assert resp2.status_code == 409
    assert resp2.json()["error"]["code"] == "CONFLICT"


def test_register_weak_password_rejected(client: TestClient):
    for weak in ("short", "alllowercase123", "ALLUPPERCASE123", "NoDigitsHere"):
        resp = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"{weak}@example.com",
                "full_name": "Weak Pass",
                "password": weak,
            },
        )
        assert resp.status_code == 422


def test_register_invalid_email_rejected(client: TestClient):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "full_name": "Bad Email",
            "password": "SecurePass123",
        },
    )
    assert resp.status_code == 422
