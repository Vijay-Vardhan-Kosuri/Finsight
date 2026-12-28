"""Cash-flow and dashboard accuracy scenario #15."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_15(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 15 Income",
            "amount": 6750,
            "transaction_date": "2026-04-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 15 Expense",
            "amount": 3000,
            "transaction_date": "2026-04-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(6750)
    assert cf["total_outflows"] == float(3000)
    assert cf["net_cash_flow"] == float(3750)
