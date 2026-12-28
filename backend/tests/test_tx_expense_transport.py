"""Domain tests for expense transactions in category Transportation."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_create_and_fetch_expense_transportation(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Transportation",
            "title": "Monthly Metro Pass",
            "amount": 120.0,
            "currency": "USD",
            "transaction_date": "2026-05-10",
            "payment_method": "credit_card",
            "notes": "Verified domain test for Transportation",
        },
    )
    assert resp.status_code == 201
    tx = resp.json()
    assert tx["transaction_type"] == "expense"
    assert tx["category_name"] == "Transportation"
    assert float(tx["amount"]) == 120.0

    fetched = client.get(f"/api/v1/transactions/{tx['id']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Monthly Metro Pass"


def test_update_and_delete_expense_transportation(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    created = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Transportation",
            "title": "Monthly Metro Pass Initial",
            "amount": 120.0,
            "transaction_date": "2026-05-12",
            "payment_method": "credit_card",
        },
    ).json()
    tx_id = created["id"]

    updated = client.put(
        f"/api/v1/transactions/{tx_id}",
        headers=headers,
        json={"title": "Monthly Metro Pass Updated", "amount": 130.0},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Monthly Metro Pass Updated"
    assert float(updated.json()["amount"]) == 130.0

    deleted = client.delete(f"/api/v1/transactions/{tx_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/transactions/{tx_id}", headers=headers).status_code == 404


def test_reject_negative_amount_expense_transportation(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Transportation",
            "title": "Invalid Negative",
            "amount": -25.00,
            "transaction_date": "2026-05-10",
        },
    )
    assert resp.status_code == 422


def test_reject_zero_amount_expense_transportation(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Transportation",
            "title": "Invalid Zero",
            "amount": 0,
            "transaction_date": "2026-05-10",
        },
    )
    assert resp.status_code == 422
