"""Tests for investment portfolio realized vs unrealized P&L and trade calculations."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_investment_realized_and_unrealized_separation(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)

    # Buy 10 shares at $100 = $1,000 invested
    create_res = client.post(
        "/api/v1/investments",
        headers=headers,
        json={
            "name": "Acme Corp",
            "symbol": "ACME",
            "asset_type": "stocks",
            "quantity": 10,
            "average_buy_price": 100,
            "current_unit_price": 120,
            "valuation_source": "manual",
        },
    )
    assert create_res.status_code == 201
    inv = create_res.json()
    inv_id = inv["id"]
    assert float(inv["invested_amount"]) == 1000.00
    assert float(inv["current_valuation"]) == 1200.00
    assert float(inv["unrealized_gain"]) == 200.00
    assert float(inv["realized_gain"]) == 0.00

    # Sell 4 shares at $150 => realized gain = 4 * (150 - 100) = $200
    sell_res = client.post(
        f"/api/v1/investments/{inv_id}/trade",
        headers=headers,
        json={
            "action": "sell",
            "quantity": 4,
            "unit_price": 150,
            "fees": 0,
            "transaction_date": "2026-03-01",
            "valuation_source": "manual",
        },
    )
    assert sell_res.status_code == 200
    after_sell = sell_res.json()
    assert float(after_sell["quantity"]) == 6.0
    assert float(after_sell["invested_amount"]) == 600.00
    assert float(after_sell["realized_gain"]) == 200.00
    # Remaining 6 shares valued at $150 = $900 => unrealized gain = $300
    assert float(after_sell["unrealized_gain"]) == 300.00

    # Oversell must be rejected
    oversell_res = client.post(
        f"/api/v1/investments/{inv_id}/trade",
        headers=headers,
        json={
            "action": "sell",
            "quantity": 10,
            "unit_price": 150,
            "transaction_date": "2026-03-02",
        },
    )
    assert oversell_res.status_code == 422
