"""Tests for organization creation and member scoping."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_organization_creation_and_membership(client: TestClient, admin_user: User, analyst_user: User):
    adm_headers = get_auth_headers(client, admin_user.email)
    org_res = client.post(
        "/api/v1/organizations",
        headers=adm_headers,
        json={"name": "Acme Finance Corp", "default_currency": "USD"},
    )
    assert org_res.status_code == 201
    org_id = org_res.json()["id"]

    add_res = client.post(
        f"/api/v1/organizations/{org_id}/members",
        headers=adm_headers,
        json={"user_email": analyst_user.email, "org_role": "analyst"},
    )
    assert add_res.status_code == 200
    assert add_res.json()["org_role"] == "analyst"

    ana_headers = get_auth_headers(client, analyst_user.email)
    orgs = client.get("/api/v1/organizations", headers=ana_headers)
    assert orgs.status_code == 200
    assert any(o["id"] == org_id for o in orgs.json())
