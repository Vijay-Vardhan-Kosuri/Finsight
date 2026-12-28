"""RBAC matrix enforcement tests for /api/v1/health/detailed."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_unauthenticated_rejected(client: TestClient):
    assert client.get("/api/v1/health/detailed").status_code == 401


def test_role_matrix_access(
    client: TestClient,
    super_admin_user: User,
    admin_user: User,
    manager_user: User,
    analyst_user: User,
    standard_user: User,
):
    cases = [
        (super_admin_user, True),
        (admin_user, True),
        (manager_user, False),
        (analyst_user, False),
        (standard_user, False),
    ]
    for usr, allowed in cases:
        headers = get_auth_headers(client, usr.email)
        resp = client.get("/api/v1/health/detailed", headers=headers)
        expected = 200 if allowed else 403
        assert resp.status_code == expected, f"Role check failed for {usr.email} on /api/v1/health/detailed"
