"""Cash-flow and dashboard accuracy scenario #09."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_09(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 9 Income",
            "amount": 5250,
            "transaction_date": "2026-10-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 9 Expense",
            "amount": 2400,
            "transaction_date": "2026-10-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(5250)
    assert cf["total_outflows"] == float(2400)
    assert cf["net_cash_flow"] == float(2850)
