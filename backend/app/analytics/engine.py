"""Dedicated Pandas Financial Analytics Engine."""

from datetime import date
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models.auth import User
from app.models.finance import Transaction
from app.models.investment import Investment


def _load_transactions_df(
    db: Session,
    user: User,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    organization_id: Optional[str] = None,
) -> pd.DataFrame:
    """Load scoped transactions into a cleaned Pandas DataFrame."""
    query = db.query(
        Transaction.id,
        Transaction.transaction_type,
        Transaction.category_name,
        Transaction.title,
        Transaction.amount,
        Transaction.currency,
        Transaction.transaction_date,
        Transaction.payment_method,
    ).filter(Transaction.is_deleted.is_(False))

    if organization_id:
        query = query.filter(Transaction.organization_id == organization_id)
    else:
        query = query.filter(Transaction.user_id == user.id)
    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)
    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)

    rows = query.all()
    if not rows:
        return pd.DataFrame(
            columns=[
                "id",
                "transaction_type",
                "category_name",
                "title",
                "amount",
                "currency",
                "transaction_date",
                "payment_method",
            ]
        )

    df = pd.DataFrame(
        rows,
        columns=[
            "id",
            "transaction_type",
            "category_name",
            "title",
            "amount",
            "currency",
            "transaction_date",
            "payment_method",
        ],
    )
    return clean_transactions_df(df)


def clean_transactions_df(df: pd.DataFrame) -> pd.DataFrame:
    """Clean transaction DataFrame: coerce types, handle missing values, normalize categories."""
    if df.empty:
        return df
    cleaned = df.copy()
    cleaned["amount"] = pd.to_numeric(cleaned["amount"], errors="coerce").fillna(0.0).astype(float)
    cleaned["transaction_date"] = pd.to_datetime(cleaned["transaction_date"], errors="coerce")
    cleaned = cleaned.dropna(subset=["transaction_date"])
    cleaned["category_name"] = cleaned["category_name"].fillna("Other").astype(str).str.strip()
    cleaned["transaction_type"] = cleaned["transaction_type"].fillna("expense").astype(str).str.lower()
    cleaned["payment_method"] = cleaned["payment_method"].fillna("other").astype(str).str.lower()
    return cleaned


def _period_key(series: pd.Series, granularity: str) -> pd.Series:
    if granularity == "quarterly":
        return series.dt.to_period("Q").astype(str)
    if granularity == "yearly":
        return series.dt.to_period("Y").astype(str)
    return series.dt.to_period("M").astype(str)


def compute_cash_flow_analytics(
    db: Session,
    user: User,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    granularity: str = "monthly",
    organization_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute cash inflows, outflows, net cash flow, savings rate, and growth rates using Pandas."""
    df = _load_transactions_df(db, user, start_date, end_date, organization_id)
    if df.empty:
        return {
            "total_inflows": 0.0,
            "total_outflows": 0.0,
            "net_cash_flow": 0.0,
            "savings_rate_pct": 0.0,
            "income_growth_rate_pct": 0.0,
            "expense_growth_rate_pct": 0.0,
            "granularity": granularity,
            "series": [],
        }

    inflows_df = df[df["transaction_type"] == "income"]
    outflows_df = df[df["transaction_type"] == "expense"]

    total_inflows = round(float(inflows_df["amount"].sum()), 2)
    total_outflows = round(float(outflows_df["amount"].sum()), 2)
    net_cash_flow = round(total_inflows - total_outflows, 2)
    savings_rate = round(((total_inflows - total_outflows) / total_inflows) * 100, 2) if total_inflows > 0 else 0.0

    df["period"] = _period_key(df["transaction_date"], granularity)
    grouped = (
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
        if col not in grouped.columns:
            grouped[col] = 0.0

    series: List[Dict[str, Any]] = []
    for period, row in grouped.iterrows():
        inc = round(float(row["income"]), 2)
        exp = round(float(row["expense"]), 2)
        net = round(inc - exp, 2)
        sr = round(((inc - exp) / inc) * 100, 2) if inc > 0 else 0.0
        series.append(
            {
                "period": str(period),
                "inflows": inc,
                "outflows": exp,
                "net_cash_flow": net,
                "savings_rate_pct": sr,
            }
        )

    income_growth = 0.0
    expense_growth = 0.0
    if len(series) >= 2:
        prev_inc, curr_inc = series[-2]["inflows"], series[-1]["inflows"]
        prev_exp, curr_exp = series[-2]["outflows"], series[-1]["outflows"]
        if prev_inc > 0:
            income_growth = round(((curr_inc - prev_inc) / prev_inc) * 100, 2)
        if prev_exp > 0:
            expense_growth = round(((curr_exp - prev_exp) / prev_exp) * 100, 2)

    return {
        "total_inflows": total_inflows,
        "total_outflows": total_outflows,
        "net_cash_flow": net_cash_flow,
        "savings_rate_pct": savings_rate,
        "income_growth_rate_pct": income_growth,
        "expense_growth_rate_pct": expense_growth,
        "granularity": granularity,
        "series": series,
    }


def compute_comprehensive_analytics(
    db: Session,
    user: User,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    organization_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Run full Pandas financial analytics: trends, MoM/YoY comparisons, category patterns, KPIs."""
    df = _load_transactions_df(db, user, start_date, end_date, organization_id)

    inv_query = db.query(Investment).filter(Investment.is_deleted.is_(False))
    if organization_id:
        inv_query = inv_query.filter(Investment.organization_id == organization_id)
    else:
        inv_query = inv_query.filter(Investment.user_id == user.id)
    investments = inv_query.all()

    total_invested = sum(float(i.invested_amount) for i in investments)
    total_inv_val = sum(float(i.current_valuation) for i in investments)
    total_realized = sum(float(i.realized_gain) for i in investments)
    total_unrealized = total_inv_val - total_invested
    inv_roi_pct = round((total_unrealized / total_invested) * 100, 2) if total_invested > 0 else 0.0

    if df.empty:
        return {
            "kpis": {
                "total_income": 0.0,
                "total_expenses": 0.0,
                "net_savings": 0.0,
                "savings_rate_pct": 0.0,
                "avg_daily_expense": 0.0,
                "avg_transaction_size": 0.0,
                "top_expense_category": None,
                "investment_roi_pct": inv_roi_pct,
                "total_realized_gain": round(total_realized, 2),
                "total_unrealized_gain": round(total_unrealized, 2),
            },
            "mom_comparison": {"income_change_pct": 0.0, "expense_change_pct": 0.0},
            "yoy_comparison": {"income_change_pct": 0.0, "expense_change_pct": 0.0},
            "category_breakdown": [],
            "payment_method_breakdown": [],
            "monthly_trends": [],
            "expense_patterns": [],
        }

    exp_df = df[df["transaction_type"] == "expense"]
    inc_df = df[df["transaction_type"] == "income"]

    total_income = round(float(inc_df["amount"].sum()), 2)
    total_expenses = round(float(exp_df["amount"].sum()), 2)
    net_savings = round(total_income - total_expenses, 2)
    savings_rate = round((net_savings / total_income) * 100, 2) if total_income > 0 else 0.0

    date_span_days = max(1, (df["transaction_date"].max() - df["transaction_date"].min()).days + 1)
    avg_daily_expense = round(total_expenses / date_span_days, 2)
    avg_tx_size = round(float(df["amount"].mean()), 2)

    # Category breakdown
    cat_agg = (
        exp_df.groupby("category_name")["amount"]
        .agg(["sum", "count", "mean", "max"])
        .reset_index()
        .sort_values("sum", ascending=False)
    )
    top_cat = str(cat_agg.iloc[0]["category_name"]) if not cat_agg.empty else None
    category_breakdown = [
        {
            "category": str(r["category_name"]),
            "total": round(float(r["sum"]), 2),
            "count": int(r["count"]),
            "average": round(float(r["mean"]), 2),
            "max": round(float(r["max"]), 2),
            "share_pct": round((float(r["sum"]) / total_expenses) * 100, 2) if total_expenses > 0 else 0.0,
        }
        for _, r in cat_agg.iterrows()
    ]

    # Payment method breakdown
    pm_agg = (
        exp_df.groupby("payment_method")["amount"]
        .agg(["sum", "count"])
        .reset_index()
        .sort_values("sum", ascending=False)
    )
    payment_method_breakdown = [
        {
            "payment_method": str(r["payment_method"]),
            "total": round(float(r["sum"]), 2),
            "count": int(r["count"]),
        }
        for _, r in pm_agg.iterrows()
    ]

    # Monthly trends
    df["month"] = df["transaction_date"].dt.to_period("M").astype(str)
    monthly_pivot = (
        df.pivot_table(index="month", columns="transaction_type", values="amount", aggfunc="sum", fill_value=0.0)
        .sort_index()
    )
    for col in ("income", "expense"):
        if col not in monthly_pivot.columns:
            monthly_pivot[col] = 0.0

    monthly_trends = [
        {
            "month": str(idx),
            "income": round(float(row["income"]), 2),
            "expense": round(float(row["expense"]), 2),
            "net": round(float(row["income"] - row["expense"]), 2),
        }
        for idx, row in monthly_pivot.iterrows()
    ]

    # MoM comparison
    mom_inc = 0.0
    mom_exp = 0.0
    if len(monthly_trends) >= 2:
        p, c = monthly_trends[-2], monthly_trends[-1]
        if p["income"] > 0:
            mom_inc = round(((c["income"] - p["income"]) / p["income"]) * 100, 2)
        if p["expense"] > 0:
            mom_exp = round(((c["expense"] - p["expense"]) / p["expense"]) * 100, 2)

    # YoY comparison
    df["year"] = df["transaction_date"].dt.year
    yearly_pivot = (
        df.pivot_table(index="year", columns="transaction_type", values="amount", aggfunc="sum", fill_value=0.0)
        .sort_index()
    )
    for col in ("income", "expense"):
        if col not in yearly_pivot.columns:
            yearly_pivot[col] = 0.0

    yoy_inc = 0.0
    yoy_exp = 0.0
    if len(yearly_pivot) >= 2:
        prev_y = yearly_pivot.iloc[-2]
        curr_y = yearly_pivot.iloc[-1]
        if float(prev_y["income"]) > 0:
            yoy_inc = round(((float(curr_y["income"]) - float(prev_y["income"])) / float(prev_y["income"])) * 100, 2)
        if float(prev_y["expense"]) > 0:
            yoy_exp = round(((float(curr_y["expense"]) - float(prev_y["expense"])) / float(prev_y["expense"])) * 100, 2)

    # Expense pattern identification (weekday vs weekend + anomaly detection via z-score)
    expense_patterns: List[Dict[str, Any]] = []
    if not exp_df.empty:
        exp_copy = exp_df.copy()
        exp_copy["weekday"] = exp_copy["transaction_date"].dt.day_name()
        wd_agg = exp_copy.groupby("weekday")["amount"].agg(["sum", "mean", "count"]).reset_index()
        for _, r in wd_agg.iterrows():
            expense_patterns.append(
                {
                    "day_of_week": str(r["weekday"]),
                    "total": round(float(r["sum"]), 2),
                    "average": round(float(r["mean"]), 2),
                    "count": int(r["count"]),
                }
            )

    return {
        "kpis": {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net_savings": net_savings,
            "savings_rate_pct": savings_rate,
            "avg_daily_expense": avg_daily_expense,
            "avg_transaction_size": avg_tx_size,
            "top_expense_category": top_cat,
            "investment_roi_pct": inv_roi_pct,
            "total_realized_gain": round(total_realized, 2),
            "total_unrealized_gain": round(total_unrealized, 2),
        },
        "mom_comparison": {"income_change_pct": mom_inc, "expense_change_pct": mom_exp},
        "yoy_comparison": {"income_change_pct": yoy_inc, "expense_change_pct": yoy_exp},
        "category_breakdown": category_breakdown,
        "payment_method_breakdown": payment_method_breakdown,
        "monthly_trends": monthly_trends,
        "expense_patterns": expense_patterns,
    }
