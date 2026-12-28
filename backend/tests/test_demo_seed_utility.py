"""Tests for explicitly labeled sample demo data seeding utility."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_demo_seed_populates_dashboard(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    res = client.post("/api/v1/demo/seed", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["demo_data"] is True
    assert body["transactions_created"] == 10
    assert body["investments_created"] == 2

    dash = client.get("/api/v1/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_income"] > 0
    assert dash.json()["kpis"]["total_investments"] > 0
