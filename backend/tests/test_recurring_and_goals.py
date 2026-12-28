"""Tests for recurring transactions, financial goals, and milestone notifications."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_recurring_rule_execution_and_goal_milestone(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)

    rule_res = client.post(
        "/api/v1/recurring",
        headers=headers,
        json={
            "transaction_type": "expense",
            "category_name": "Utilities",
            "title": "Fiber Internet",
            "amount": 75.00,
            "frequency": "monthly",
            "start_date": "2026-01-01",
        },
    )
    assert rule_res.status_code == 201
    rule_id = rule_res.json()["id"]

    exec_res = client.post(f"/api/v1/recurring/{rule_id}/execute", headers=headers)
    assert exec_res.status_code == 200
    assert exec_res.json()["is_recurring"] is True

    # Goal creation and completion milestone notification
    goal_res = client.post(
        "/api/v1/goals",
        headers=headers,
        json={
            "name": "Emergency Buffer",
            "goal_type": "emergency_fund",
            "target_amount": 1000.00,
            "current_amount": 600.00,
            "target_date": "2027-01-01",
        },
    )
    assert goal_res.status_code == 201
    goal_id = goal_res.json()["id"]
    assert float(goal_res.json()["completion_pct"]) == 60.0

    contrib_res = client.post(
        f"/api/v1/goals/{goal_id}/contributions",
        headers=headers,
        json={"amount": 400.00, "contribution_date": "2026-05-01"},
    )
    assert contrib_res.status_code == 200
    assert contrib_res.json()["status"] == "completed"
    assert float(contrib_res.json()["completion_pct"]) == 100.0

    notifs = client.get("/api/v1/notifications", headers=headers).json()
    assert notifs["unread_count"] >= 1
