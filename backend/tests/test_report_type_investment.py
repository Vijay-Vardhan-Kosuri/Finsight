"""Export verification tests for report type 'investment'."""

from fastapi.testclient import TestClient

from app.models.auth import User
from tests.conftest import get_auth_headers


def test_generate_and_download_investment_csv_and_pdf(client: TestClient, standard_user: User):
    headers = get_auth_headers(client, standard_user.email)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "transaction_type": "income",
            "category_name": "Salary",
            "title": "Report Seed Income",
            "amount": 2500.0,
            "transaction_date": "2026-05-01",
        },
    )
    for fmt in ("csv", "xlsx", "pdf"):
        res = client.post(
            "/api/v1/reports/generate",
            headers=headers,
            json={
                "report_type": "investment",
                "export_format": fmt,
                "start_date": "2026-01-01",
                "end_date": "2026-12-31",
            },
        )
        assert res.status_code == 201
        rid = res.json()["id"]
        dl = client.get(f"/api/v1/reports/{rid}/download", headers=headers)
        assert dl.status_code == 200
        assert len(dl.content) > 0
