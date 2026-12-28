"""Time-series cash-flow and savings forecasting using Pandas and NumPy."""

from datetime import date
from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.analytics.engine import _load_transactions_df
from app.models.auth import User


def forecast_cash_flow(
    db: Session,
    user: User,
    months_ahead: int = 3,
    organization_id: str | None = None,
) -> Dict[str, Any]:
    """Project monthly inflows, outflows, and net savings using linear trend regression."""
    months_ahead = max(1, min(months_ahead, 24))
    df = _load_transactions_df(db, user, organization_id=organization_id)
    if df.empty:
        return {"historical_months": 0, "projections": []}

    df["period"] = df["transaction_date"].dt.to_period("M")
    pivot = (
        df.pivot_table(
            index="period",
            columns="transaction_type",
            values="amount",
            aggfunc="sum",
            fill_value=0.0,
        )
        .sort_index()
    )
    for col in ("income", "expense"):
        if col not in pivot.columns:
            pivot[col] = 0.0

    n = len(pivot)
    x = np.arange(n, dtype=float)
    inc_y = pivot["income"].to_numpy(dtype=float)
    exp_y = pivot["expense"].to_numpy(dtype=float)

    if n >= 2:
        inc_slope, inc_intercept = np.polyfit(x, inc_y, 1)
        exp_slope, exp_intercept = np.polyfit(x, exp_y, 1)
    else:
        inc_slope, inc_intercept = 0.0, float(inc_y[0])
        exp_slope, exp_intercept = 0.0, float(exp_y[0])

    last_period = pivot.index[-1]
    projections: List[Dict[str, Any]] = []
    for step in range(1, months_ahead + 1):
        idx = n - 1 + step
        proj_inc = max(0.0, round(float(inc_slope * idx + inc_intercept), 2))
        proj_exp = max(0.0, round(float(exp_slope * idx + exp_intercept), 2))
        target_period = (last_period + step).strftime("%Y-%m")
        projections.append(
            {
                "period": target_period,
                "projected_income": proj_inc,
                "projected_expense": proj_exp,
                "projected_net": round(proj_inc - proj_exp, 2),
            }
        )

    return {"historical_months": n, "projections": projections}
