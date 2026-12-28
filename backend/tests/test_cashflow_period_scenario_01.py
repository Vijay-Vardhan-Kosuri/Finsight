"""Cash-flow and dashboard accuracy scenario #01."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_01(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 1 Income",
            "amount": 3250,
            "transaction_date": "2026-02-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 1 Expense",
            "amount": 1600,
            "transaction_date": "2026-02-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(3250)
    assert cf["total_outflows"] == float(1600)
    assert cf["net_cash_flow"] == float(1650)
