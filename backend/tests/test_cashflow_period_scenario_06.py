"""Cash-flow and dashboard accuracy scenario #06."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_06(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 6 Income",
            "amount": 4500,
            "transaction_date": "2026-07-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 6 Expense",
            "amount": 2100,
            "transaction_date": "2026-07-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(4500)
    assert cf["total_outflows"] == float(2100)
    assert cf["net_cash_flow"] == float(2400)
