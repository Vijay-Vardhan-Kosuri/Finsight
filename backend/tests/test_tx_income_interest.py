"""Domain tests for income transactions in category Interest."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_create_and_fetch_income_interest(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Interest",
            "title": "CD Interest",
            "amount": 95.2,
            "currency": "USD",
            "transaction_date": "2026-05-10",
            "payment_method": "bank_transfer",
            "notes": "Verified domain test for Interest",
        },
    )
    assert resp.status_code == 201
    tx = resp.json()
    assert tx["transaction_type"] == "income"
    assert tx["category_name"] == "Interest"
    assert float(tx["amount"]) == 95.2

    fetched = client.get(f"/api/v1/transactions/{tx['id']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "CD Interest"


def test_update_and_delete_income_interest(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    created = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Interest",
            "title": "CD Interest Initial",
            "amount": 95.2,
            "transaction_date": "2026-05-12",
            "payment_method": "bank_transfer",
        },
    ).json()
    tx_id = created["id"]

    updated = client.put(
        f"/api/v1/transactions/{tx_id}",
        headers=headers,
        json={"title": "CD Interest Updated", "amount": 105.2},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "CD Interest Updated"
    assert float(updated.json()["amount"]) == 105.2

    deleted = client.delete(f"/api/v1/transactions/{tx_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/transactions/{tx_id}", headers=headers).status_code == 404


def test_reject_negative_amount_income_interest(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Interest",
            "title": "Invalid Negative",
            "amount": -25.00,
            "transaction_date": "2026-05-10",
        },
    )
    assert resp.status_code == 422


def test_reject_zero_amount_income_interest(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    resp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Interest",
            "title": "Invalid Zero",
            "amount": 0,
            "transaction_date": "2026-05-10",
        },
    )
    assert resp.status_code == 422
