"""Cash-flow and dashboard accuracy scenario #13."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_cashflow_scenario_13(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Scenario 13 Income",
            "amount": 6250,
            "transaction_date": "2026-02-01",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Housing",
            "title": "Scenario 13 Expense",
            "amount": 2800,
            "transaction_date": "2026-02-05",
        },
    )
    cf = client.get("/api/v1/cash-flow?granularity=quarterly", headers=headers).json()
    assert cf["total_inflows"] == float(6250)
    assert cf["total_outflows"] == float(2800)
    assert cf["net_cash_flow"] == float(3450)
