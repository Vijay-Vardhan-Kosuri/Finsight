"""Cash-flow and dashboard accuracy scenario #02."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_02(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 2 Income",
            "amount": 3500,
            "transaction_date": "2026-03-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 2 Expense",
            "amount": 1700,
            "transaction_date": "2026-03-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(3500)
    assert cf["total_outflows"] == float(1700)
    assert cf["net_cash_flow"] == float(1800)
