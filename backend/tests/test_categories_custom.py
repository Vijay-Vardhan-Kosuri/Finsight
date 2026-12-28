"""Tests for listing system categories and creating custom user categories."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_custom_expense_and_income_categories(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    exp_list = client.get("/api/v1/categories/expense", headers=headers)
    assert exp_list.status_code == 200
    assert any(c["name"] == "Food" for c in exp_list.json())

    inc_list = client.get("/api/v1/categories/income", headers=headers)
    assert inc_list.status_code == 200
    assert any(c["name"] == "Salary" for c in inc_list.json())

    created = client.post(
        "/api/v1/categories/expense",
        headers=headers,
        json={"name": "Subscriptions", "color": "#6366f1"},
    )
    assert created.status_code == 201
    assert created.json()["name"] == "Subscriptions"
