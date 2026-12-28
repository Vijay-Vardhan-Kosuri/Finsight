"""Account balance reconciliation service."""

from decimal import Decimal
from typing import Dict, List
from sqlalchemy.orm import Session

from app.models.auth import User
from app.models.finance import FinancialAccount, Transaction


def reconcile_user_accounts(db: Session, user: User) -> List[Dict[str, object]]:
    """Verify each financial account's current_balance against initial_balance + net transactions."""
    accounts = (
        db.query(FinancialAccount)
        .filter(FinancialAccount.user_id == user.id, FinancialAccount.is_deleted.is_(False))
        .all()
    )
    results: List[Dict[str, object]] = []
    for acct in accounts:
        txs = (
            db.query(Transaction)
            .filter(Transaction.account_id == acct.id, Transaction.is_deleted.is_(False))
            .all()
        )
        net_delta = Decimal("0.0000")
        for tx in txs:
            if tx.transaction_type == "income":
                net_delta += tx.amount
            elif tx.transaction_type == "expense":
                net_delta -= tx.amount
        expected = (acct.initial_balance or Decimal("0")) + net_delta
        discrepancy = (acct.current_balance or Decimal("0")) - expected
        results.append(
            {
                "account_id": acct.id,
                "account_name": acct.name,
                "recorded_balance": float(acct.current_balance),
                "expected_balance": float(expected),
                "discrepancy": float(discrepancy),
                "is_reconciled": discrepancy == Decimal("0"),
            }
        )
    return results
