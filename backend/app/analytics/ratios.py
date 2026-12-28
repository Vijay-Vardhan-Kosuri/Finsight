"""Financial health ratios calculator (liquidity, savings, investment allocation, debt-to-asset)."""

from decimal import Decimal
from typing import Dict
from sqlalchemy.orm import Session

from app.models.auth import User
from app.models.finance import FinancialAccount, Transaction
from app.models.investment import Investment


def compute_financial_ratios(db: Session, user: User) -> Dict[str, float]:
    """Compute personal/business financial health ratios from persisted records."""
    accounts = (
        db.query(FinancialAccount)
        .filter(FinancialAccount.user_id == user.id, FinancialAccount.is_deleted.is_(False))
        .all()
    )
    investments = (
        db.query(Investment)
        .filter(Investment.user_id == user.id, Investment.is_deleted.is_(False))
        .all()
    )
    txs = (
        db.query(Transaction)
        .filter(Transaction.user_id == user.id, Transaction.is_deleted.is_(False))
        .all()
    )

    liquid_assets = sum(
        float(a.current_balance)
        for a in accounts
        if a.account_type in ("checking", "savings", "cash", "business") and float(a.current_balance) > 0
    )
    liabilities = sum(
        abs(float(a.current_balance))
        for a in accounts
        if a.account_type == "credit_card" or float(a.current_balance) < 0
    )
    inv_assets = sum(float(i.current_valuation) for i in investments)
    total_assets = liquid_assets + inv_assets

    total_income = sum(float(t.amount) for t in txs if t.transaction_type == "income")
    total_expense = sum(float(t.amount) for t in txs if t.transaction_type == "expense")

    savings_rate = ((total_income - total_expense) / total_income) * 100 if total_income > 0 else 0.0
    expense_ratio = (total_expense / total_income) * 100 if total_income > 0 else 0.0
    investment_weight = (inv_assets / total_assets) * 100 if total_assets > 0 else 0.0
    debt_to_asset = (liabilities / total_assets) * 100 if total_assets > 0 else 0.0

    return {
        "liquid_assets": round(liquid_assets, 2),
        "investment_assets": round(inv_assets, 2),
        "total_liabilities": round(liabilities, 2),
        "net_worth": round(total_assets - liabilities, 2),
        "savings_rate_pct": round(savings_rate, 2),
        "expense_to_income_pct": round(expense_ratio, 2),
        "investment_to_asset_pct": round(investment_weight, 2),
        "debt_to_asset_pct": round(debt_to_asset, 2),
    }
