"""Tests for Pandas forecasting, anomaly detection, and financial health ratios."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_forecasting_anomalies_and_ratios(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)

    txs = [
        ("income", "Salary", "Jan Salary", 4000.0, "2026-01-01"),
        ("income", "Salary", "Feb Salary", 4200.0, "2026-02-01"),
        ("expense", "Food", "Groceries 1", 100.0, "2026-01-05"),
        ("expense", "Food", "Groceries 2", 110.0, "2026-01-12"),
        ("expense", "Food", "Groceries 3", 95.0, "2026-02-05"),
        ("expense", "Food", "Groceries 4", 105.0, "2026-02-12"),
        ("expense", "Shopping", "Major Appliance", 2500.0, "2026-02-20"),
    ]
    for t_type, cat, title, amt, dt in txs:
        client.post(
            "/api/v1/transactions",
            headers=headers,
            json={
                "transaction_type": t_type,
                "category_name": cat,
                "title": title,
                "amount": amt,
                "transaction_date": dt,
            },
        )

    fc = client.get("/api/v1/analytics/forecast?months_ahead=3", headers=headers)
    assert fc.status_code == 200
    assert fc.json()["historical_months"] == 2
    assert len(fc.json()["projections"]) == 3

    anom = client.get("/api/v1/analytics/anomalies?z_threshold=1.5", headers=headers)
    assert anom.status_code == 200
    assert len(anom.json()["items"]) >= 1
    assert anom.json()["items"][0]["title"] == "Major Appliance"

    ratios = client.get("/api/v1/analytics/ratios", headers=headers)
    assert ratios.status_code == 200
    assert ratios.json()["savings_rate_pct"] > 0
