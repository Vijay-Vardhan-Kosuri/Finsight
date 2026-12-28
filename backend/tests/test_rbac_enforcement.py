"""Tests for RBAC enforcement across Super Admin, Admin, Financial Manager, Analyst, and Standard User."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_super_admin_full_access(client: TestClient, super_admin_user: User):
    headers = get_auth_headers(client, super_admin_user.email)
    assert client.get("/api/v1/users", headers=headers).status_code == 200
    assert client.get("/api/v1/roles", headers=headers).status_code == 200
    assert client.get("/api/v1/audit-logs", headers=headers).status_code == 200
    assert client.get("/api/v1/settings", headers=headers).status_code == 200

    role_resp = client.post(
        "/api/v1/roles",
        headers=headers,
        json={
            "name": "auditor",
            "display_name": "External Auditor",
            "permission_codes": ["analytics:read", "reports:read"],
        },
    )
    assert role_resp.status_code == 201
    role_id = role_resp.json()["id"]
    assert client.delete(f"/api/v1/roles/{role_id}", headers=headers).status_code == 204


def test_admin_cannot_modify_super_admin_or_system_settings(
    client: TestClient, admin_user: User, super_admin_user: User
):
    admin_headers = get_auth_headers(client, admin_user.email)
    assert client.get("/api/v1/users", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/settings", headers=admin_headers).status_code == 403

    # Admin cannot modify Super Admin
    resp = client.put(
        f"/api/v1/users/{super_admin_user.id}",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert resp.status_code == 403


def test_analyst_read_only_enforcement(client: TestClient, analyst_user: User):
    headers = get_auth_headers(client, analyst_user.email)
    assert client.get("/api/v1/analytics", headers=headers).status_code == 200
    assert client.get("/api/v1/transactions", headers=headers).status_code == 200

    # Analyst cannot create transactions or budgets
    tx_resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Food",
            "title": "Blocked",
            "amount": 25.0,
            "transaction_date": "2026-01-15",
        },
    )
    assert tx_resp.status_code == 403


def test_standard_user_isolated_from_other_users_and_admin(
    client: TestClient, standard_user: User, manager_user: User
):
    std_headers = get_auth_headers(client, standard_user.email)
    mgr_headers = get_auth_headers(client, manager_user.email)

    assert client.get("/api/v1/users", headers=std_headers).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=std_headers).status_code == 403

    # Manager creates a private transaction
    create_resp = client.post(
        "/api/v1/transactions",
        headers=mgr_headers,
        json={
            "transaction_type": "expense",
            "category_name": "Utilities",
            "title": "Manager Private Expense",
            "amount": 120.0,
            "transaction_date": "2026-02-01",
        },
    )
    assert create_resp.status_code == 201
    tx_id = create_resp.json()["id"]

    # Standard user cannot read or delete Manager's transaction
    assert client.get(f"/api/v1/transactions/{tx_id}", headers=std_headers).status_code == 403
    assert client.delete(f"/api/v1/transactions/{tx_id}", headers=std_headers).status_code == 403
