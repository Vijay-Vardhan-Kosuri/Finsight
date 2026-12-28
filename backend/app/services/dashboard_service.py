"""Dashboard aggregation service backed by real PostgreSQL/SQLite database records."""

from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.analytics.engine import compute_cash_flow_analytics, compute_comprehensive_analytics
from app.models.auth import User
from app.models.finance import FinancialAccount, Transaction
from app.models.investment import Investment
from app.services.planning_service import list_goals


def get_dashboard_summary(
    db: Session,
    user: User,
    *,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    view: str = "monthly",
    currency: Optional[str] = None,
    organization_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Calculate all dashboard KPIs, charts, recent transactions, and goal progress from DB."""
    tx_base = db.query(Transaction).filter(Transaction.is_deleted.is_(False))
    acct_base = db.query(FinancialAccount).filter(FinancialAccount.is_deleted.is_(False))
    inv_base = db.query(Investment).filter(Investment.is_deleted.is_(False))

    if organization_id:
        tx_base = tx_base.filter(Transaction.organization_id == organization_id)
        acct_base = acct_base.filter(FinancialAccount.organization_id == organization_id)
        inv_base = inv_base.filter(Investment.organization_id == organization_id)
    else:
        tx_base = tx_base.filter(Transaction.user_id == user.id)
        acct_base = acct_base.filter(FinancialAccount.user_id == user.id)
        inv_base = inv_base.filter(Investment.user_id == user.id)

    if start_date:
        tx_base = tx_base.filter(Transaction.transaction_date >= start_date)
    if end_date:
        tx_base = tx_base.filter(Transaction.transaction_date <= end_date)

    total_income = float(
        tx_base.filter(Transaction.transaction_type == "income")
        .with_entities(func.coalesce(func.sum(Transaction.amount), 0))
        .scalar()
        or 0
    )
    total_expenses = float(
        tx_base.filter(Transaction.transaction_type == "expense")
        .with_entities(func.coalesce(func.sum(Transaction.amount), 0))
        .scalar()
        or 0
    )
    current_balance = float(
        acct_base.with_entities(func.coalesce(func.sum(FinancialAccount.current_balance), 0)).scalar()
        or 0
    )
    total_investments = float(
        inv_base.with_entities(func.coalesce(func.sum(Investment.current_valuation), 0)).scalar()
        or 0
    )

    # If user has no explicit financial accounts, derive liquid balance from income - expenses
    has_accounts = acct_base.count() > 0
    effective_balance = current_balance if has_accounts else (total_income - total_expenses)
    net_worth = round(effective_balance + total_investments, 2)
    monthly_savings = round(total_income - total_expenses, 2)

    cash_flow = compute_cash_flow_analytics(
        db,
        user,
        start_date=start_date,
        end_date=end_date,
        granularity=view,
        organization_id=organization_id,
    )
    analytics = compute_comprehensive_analytics(
        db,
        user,
        start_date=start_date,
        end_date=end_date,
        organization_id=organization_id,
    )

    recent_txs = (
        tx_base.order_by(Transaction.transaction_date.desc(), Transaction.created_at.desc())
        .limit(8)
        .all()
    )
    recent_serialized: List[Dict[str, Any]] = [
        {
            "id": t.id,
            "title": t.title,
            "transaction_type": t.transaction_type,
            "category_name": t.category_name,
            "amount": float(t.amount),
            "currency": t.currency,
            "transaction_date": t.transaction_date.isoformat(),
            "payment_method": t.payment_method,
        }
        for t in recent_txs
    ]

    goals = list_goals(db, user, organization_id=organization_id)
    goal_progress = [
        {
            "id": g.id,
            "name": g.name,
            "goal_type": g.goal_type,
            "target_amount": float(g.target_amount),
            "current_amount": float(g.current_amount),
            "completion_pct": float(g.completion_pct),
            "target_date": g.target_date.isoformat(),
            "status": g.status,
        }
        for g in goals[:5]
    ]

    return {
        "currency": (currency or user.preferred_currency).upper(),
        "kpis": {
            "total_income": round(total_income, 2),
            "total_expenses": round(total_expenses, 2),
            "current_balance": round(effective_balance, 2),
            "monthly_savings": monthly_savings,
            "total_investments": round(total_investments, 2),
            "net_worth": net_worth,
            "savings_rate_pct": cash_flow["savings_rate_pct"],
        },
        "cash_flow_series": cash_flow["series"],
        "monthly_trends": analytics["monthly_trends"],
        "expense_category_distribution": analytics["category_breakdown"],
        "recent_transactions": recent_serialized,
        "goal_progress": goal_progress,
    }
