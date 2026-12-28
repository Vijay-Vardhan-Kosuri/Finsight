"""Investment tests for asset type mutual_funds."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_create_and_value_mutual_funds(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    res = client.post(
        "/api/v1/investments",
        headers=headers,
        json={
            "name": "Balanced Growth Fund",
            "symbol": "BGF",
            "asset_type": "mutual_funds",
            "quantity": 50,
            "average_buy_price": 42.0,
            "current_unit_price": 46.5,
            "valuation_source": "manual",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["asset_type"] == "mutual_funds"
    assert data["valuation_source"] == "manual"
    expected_invested = round(50 * 42.0, 2)
    expected_val = round(50 * 46.5, 2)
    assert float(data["invested_amount"]) == expected_invested
    assert float(data["current_valuation"]) == expected_val
    assert float(data["unrealized_gain"]) == round(expected_val - expected_invested, 2)


def test_dividend_and_history_mutual_funds(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    inv = client.post(
        "/api/v1/investments",
        headers=headers,
        json={
            "name": "Balanced Growth Fund",
            "symbol": "BGF",
            "asset_type": "mutual_funds",
            "quantity": 50,
            "average_buy_price": 42.0,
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
