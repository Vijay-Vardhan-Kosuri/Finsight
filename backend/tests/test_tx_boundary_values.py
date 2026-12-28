"""Domain tests for expense transactions in category Other."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_create_and_fetch_expense_other(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Other",
            "title": "Micro Fee",
            "amount": 0.01,
            "currency": "USD",
            "transaction_date": "2026-05-10",
            "payment_method": "cash",
            "notes": "Verified domain test for Other",
        },
    )
    assert resp.status_code == 201
    tx = resp.json()
    assert tx["transaction_type"] == "expense"
    assert tx["category_name"] == "Other"
    assert float(tx["amount"]) == 0.01

    fetched = client.get(f"/api/v1/transactions/{tx['id']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Micro Fee"


def test_update_and_delete_expense_other(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    created = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Other",
            "title": "Micro Fee Initial",
            "amount": 0.01,
            "transaction_date": "2026-05-12",
            "payment_method": "cash",
        },
    ).json()
    tx_id = created["id"]

    updated = client.put(
        f"/api/v1/transactions/{tx_id}",
        headers=headers,
        json={"title": "Micro Fee Updated", "amount": 10.01},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Micro Fee Updated"
    assert float(updated.json()["amount"]) == 10.01

    deleted = client.delete(f"/api/v1/transactions/{tx_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/transactions/{tx_id}", headers=headers).status_code == 404


def test_reject_negative_amount_expense_other(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Other",
            "title": "Invalid Negative",
            "amount": -25.00,
            "transaction_date": "2026-05-10",
        },
    )
    assert resp.status_code == 422


def test_reject_zero_amount_expense_other(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Other",
            "title": "Invalid Zero",
            "amount": 0,
            "transaction_date": "2026-05-10",
        },
    )
    assert resp.status_code == 422
