"""Investment tests for asset type other."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_create_and_value_other(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    res = client.post(
        "/api/v1/investments",
        headers=headers,
        json={
            "name": "REIT Private Trust",
            "symbol": "REIT1",
            "asset_type": "other",
            "quantity": 100,
            "average_buy_price": 15.0,
            "current_unit_price": 16.5,
            "valuation_source": "manual",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["asset_type"] == "other"
    assert data["valuation_source"] == "manual"
    expected_invested = round(100 * 15.0, 2)
    expected_val = round(100 * 16.5, 2)
    assert float(data["invested_amount"]) == expected_invested
    assert float(data["current_valuation"]) == expected_val
    assert float(data["unrealized_gain"]) == round(expected_val - expected_invested, 2)


def test_dividend_and_history_other(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    inv = client.post(
        "/api/v1/investments",
        headers=headers,
        json={
            "name": "REIT Private Trust",
            "symbol": "REIT1",
            "asset_type": "other",
            "quantity": 100,
            "average_buy_price": 15.0,
            "valuation_source": "imported",
        },
    ).json()
    inv_id = inv["id"]

    div = client.post(
        f"/api/v1/investments/{inv_id}/trade",
        headers=headers,
        json={
            "action": "dividend",
            "quantity": 1,
            "unit_price": 45.0,
            "fees": 0,
            "transaction_date": "2026-06-01",
            "valuation_source": "imported",
        },
    )
    assert div.status_code == 200
    assert float(div.json()["realized_gain"]) == 45.0

    hist = client.get(f"/api/v1/investments/{inv_id}/transactions", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 2
