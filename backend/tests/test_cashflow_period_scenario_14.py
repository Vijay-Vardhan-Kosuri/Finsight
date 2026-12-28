"""Cash-flow and dashboard accuracy scenario #14."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_14(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 14 Income",
            "amount": 6500,
            "transaction_date": "2026-03-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 14 Expense",
            "amount": 2900,
            "transaction_date": "2026-03-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(6500)
    assert cf["total_outflows"] == float(2900)
    assert cf["net_cash_flow"] == float(3600)
