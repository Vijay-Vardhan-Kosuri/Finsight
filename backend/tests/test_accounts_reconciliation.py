"""Tests for financial accounts CRUD, balance synchronization, and reconciliation."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_account_crud_and_balance_reconciliation(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)

    acct_res = client.post(
        "/api/v1/accounts",
        headers=headers,
        json={
            "name": "Operating Checking",
            "account_type": "checking",
            "institution_name": "FinBank",
            "currency": "USD",
            "initial_balance": 1000.00,
        },
    )
    assert acct_res.status_code == 201
    acct_id = acct_res.json()["id"]
    assert float(acct_res.json()["current_balance"]) == 1000.00

    # Add income (+500) and expense (-200)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Bonus",
            "amount": 500.00,
            "transaction_date": "2026-04-01",
            "account_id": acct_id,
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Food",
            "title": "Dinner",
            "amount": 200.00,
            "transaction_date": "2026-04-02",
            "account_id": acct_id,
        },
    )

    reconcile = client.get("/api/v1/accounts/reconcile", headers=headers)
    assert reconcile.status_code == 200
    items = reconcile.json()["items"]
    assert len(items) == 1
    assert items[0]["expected_balance"] == 1300.0
    assert items[0]["recorded_balance"] == 1300.0
    assert items[0]["is_reconciled"] is True

    # Delete account
    assert client.delete(f"/api/v1/accounts/{acct_id}", headers=headers).status_code == 204
