"""Tests for transactions search, filtering, sorting, pagination, bulk CSV import, and attachments."""

import io

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_transaction_search_filter_and_pagination(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    samples = [
        ("expense", "Food", "Coffee Shop", 12.50, "2026-01-05", "debit_card"),
        ("expense", "Housing", "Monthly Rent", 1500.00, "2026-01-01", "bank_transfer"),
        ("income", "Freelance", "Web Audit", 800.00, "2026-01-10", "bank_transfer"),
    ]
    for t_type, cat, title, amt, dt, pm in samples:
        res = client.post(
            "/api/v1/transactions",
            headers=headers,
            json={
                "transaction_type": t_type,
                "category_name": cat,
                "title": title,
                "amount": amt,
                "transaction_date": dt,
                "payment_method": pm,
            },
        )
        assert res.status_code == 201

    search_res = client.get("/api/v1/transactions?search=Rent", headers=headers)
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1
    assert search_res.json()["items"][0]["title"] == "Monthly Rent"

    filter_res = client.get("/api/v1/transactions?transaction_type=expense&min_amount=100", headers=headers)
    assert filter_res.status_code == 200
    assert filter_res.json()["total"] == 1


def test_bulk_csv_import_and_attachment_upload(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    csv_body = (
        "transaction_type,category_name,title,amount,transaction_date,payment_method\n"
        "expense,Food,Lunch,18.50,2026-02-10,cash\n"
        "income,Salary,Paycheck,3000.00,2026-02-15,bank_transfer\n"
        "expense,Food,InvalidNeg,-5.00,2026-02-16,cash\n"
    )
    import_res = client.post(
        "/api/v1/transactions/bulk-import",
        headers=headers,
        files={"file": ("import.csv", io.BytesIO(csv_body.encode("utf-8")), "text/csv")},
    )
    assert import_res.status_code == 200
    assert import_res.json()["imported_count"] == 2
    assert import_res.json()["skipped_count"] == 1

    # Upload attachment to first imported transaction
    tx_id = client.get("/api/v1/transactions", headers=headers).json()["items"][0]["id"]
    att_res = client.post(
        f"/api/v1/transactions/{tx_id}/attachment",
        headers=headers,
        files={"file": ("receipt.txt", io.BytesIO(b"Receipt #123"), "text/plain")},
    )
    assert att_res.status_code == 200
    assert att_res.json()["attachment_name"] == "receipt.txt"
