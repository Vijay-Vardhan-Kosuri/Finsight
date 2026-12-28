"""Budget utilization and alert tests (test_budget_monthly_overspent.py)."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_budget_utilization_and_alerts(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Food",
            "title": "Tracked Spend",
            "amount": 620,
            "transaction_date": "2026-04-15",
        },
    )
    res = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "name": "Test Budget monthly",
            "period_type": "monthly",
            "start_date": "2026-04-01",
            "end_date": "2026-04-30",
            "total_limit": 500,
            "alert_threshold_pct": 80,
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert float(data["actual_spent"]) == float(620)
    assert data["alert_triggered"] is True
    assert data["is_overspent"] is True
