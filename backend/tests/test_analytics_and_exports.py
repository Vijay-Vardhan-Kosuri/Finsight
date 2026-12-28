"""Tests for Pandas cash-flow, analytics engine, budgets, goals, and CSV/Excel/PDF exports."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_end_to_end_analytics_budgets_and_exports(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)

    # Record income and expenses
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "March Salary",
            "amount": 5000.00,
            "transaction_date": "2026-03-01",
            "payment_method": "bank_transfer",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Food",
            "title": "Groceries",
            "amount": 1200.00,
            "transaction_date": "2026-03-10",
            "payment_method": "debit_card",
        },
    )

    # Create budget with 1000 limit => triggers overspending alert
    budget_res = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "name": "March Budget",
            "period_type": "monthly",
            "start_date": "2026-03-01",
            "end_date": "2026-03-31",
            "total_limit": 1000.00,
            "alert_threshold_pct": 80,
        },
    )
    assert budget_res.status_code == 201
    b = budget_res.json()
    assert b["is_overspent"] is True
    assert float(b["actual_spent"]) == 1200.00

    # Verify Cash Flow Pandas calculation
    cf_res = client.get("/api/v1/cash-flow", headers=headers)
    assert cf_res.status_code == 200
    cf = cf_res.json()
    assert cf["total_inflows"] == 5000.0
    assert cf["total_outflows"] == 1200.0
    assert cf["net_cash_flow"] == 3800.0
    assert cf["savings_rate_pct"] == 76.0

    # Verify CSV, XLSX, and PDF report exports
    for fmt in ("csv", "xlsx", "pdf"):
        rep_res = client.post(
            "/api/v1/reports/generate",
            headers=headers,
            json={
                "report_type": "monthly",
                "export_format": fmt,
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
            },
        )
        assert rep_res.status_code == 201
        rep_id = rep_res.json()["id"]
        dl_res = client.get(f"/api/v1/reports/{rep_id}/download", headers=headers)
        assert dl_res.status_code == 200
        assert len(dl_res.content) > 0
