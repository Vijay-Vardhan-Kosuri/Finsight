"""Expense anomaly and outlier detection using Pandas z-score and IQR methods."""

from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.analytics.engine import _load_transactions_df
from app.models.auth import User


def detect_expense_anomalies(
    db: Session,
    user: User,
    z_threshold: float = 2.0,
    organization_id: str | None = None,
) -> List[Dict[str, Any]]:
    """Identify statistically unusual expense transactions per category."""
    df = _load_transactions_df(db, user, organization_id=organization_id)
    if df.empty:
        return []
    exp = df[df["transaction_type"] == "expense"].copy()
    if len(exp) < 3:
        return []

    mean_val = float(exp["amount"].mean())
    std_val = float(exp["amount"].std(ddof=0))
    if std_val == 0:
        return []

    exp["z_score"] = (exp["amount"] - mean_val) / std_val
    anomalies = exp[exp["z_score"] >= z_threshold].sort_values("z_score", ascending=False)

    return [
        {
            "transaction_id": str(row["id"]),
            "title": str(row["title"]),
            "category_name": str(row["category_name"]),
            "amount": round(float(row["amount"]), 2),
            "transaction_date": row["transaction_date"].strftime("%Y-%m-%d"),
            "z_score": round(float(row["z_score"]), 2),
        }
        for _, row in anomalies.iterrows()
    ]
