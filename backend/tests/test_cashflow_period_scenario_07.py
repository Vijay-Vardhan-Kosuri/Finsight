"""Cash-flow and dashboard accuracy scenario #07."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_07(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 7 Income",
            "amount": 4750,
            "transaction_date": "2026-08-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 7 Expense",
            "amount": 2200,
            "transaction_date": "2026-08-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(4750)
    assert cf["total_outflows"] == float(2200)
    assert cf["net_cash_flow"] == float(2550)
