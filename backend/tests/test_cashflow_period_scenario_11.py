"""Cash-flow and dashboard accuracy scenario #11."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_11(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 11 Income",
            "amount": 5750,
            "transaction_date": "2026-12-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 11 Expense",
            "amount": 2600,
            "transaction_date": "2026-12-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(5750)
    assert cf["total_outflows"] == float(2600)
    assert cf["net_cash_flow"] == float(3150)
