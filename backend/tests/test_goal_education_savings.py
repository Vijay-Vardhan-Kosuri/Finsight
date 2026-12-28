"""Financial goal tests for education_savings."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_goal_lifecycle_education_savings(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    res = client.post(
        "/api/v1/goals",
        headers=headers,
        json={
            "name": "My Education Savings",
            "goal_type": "education_savings",
            "target_amount": 5000.00,
            "current_amount": 1000.00,
            "target_date": "2027-12-31",
            "priority": "high",
        },
    )
    assert res.status_code == 201
    g = res.json()
    assert float(g["remaining_amount"]) == 4000.00
    assert float(g["completion_pct"]) == 20.00

    upd = client.put(
        f"/api/v1/goals/{g['id']}",
        headers=headers,
        json={"target_amount": 4000.00},
    )
    assert upd.status_code == 200
    assert float(upd.json()["completion_pct"]) == 25.00

    assert client.delete(f"/api/v1/goals/{g['id']}", headers=headers).status_code == 204
