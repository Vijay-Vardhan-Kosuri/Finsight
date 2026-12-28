"""Sample demo data seeding utility (clearly identified as demo data)."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Dict
from sqlalchemy.orm import Session

from app.models.auth import User
from app.schemas.finance import FinancialAccountCreate, TransactionCreate
from app.schemas.investments_planning import (
    BudgetCategoryInput,
    BudgetCreate,
    FinancialGoalCreate,
    InvestmentCreate,
)
from app.services import finance_service, investment_service, planning_service


def seed_demo_data_for_user(db: Session, user: User) -> Dict[str, int]:
    """Populate realistic sample accounts, transactions, investments, budgets, and goals."""
    today = date.today()
    month_start = date(today.year, today.month, 1)
    month_end = date(today.year, today.month, 28)

    checking = finance_service.create_account(
        db,
        user,
        FinancialAccountCreate(
            name="Primary Checking (Demo)",
            account_type="checking",
            institution_name="FinSight Demo Bank",
            currency=user.preferred_currency,
            initial_balance=Decimal("8500.00"),
        ),
    )
    savings = finance_service.create_account(
        db,
        user,
        FinancialAccountCreate(
            name="High-Yield Savings (Demo)",
            account_type="savings",
            institution_name="FinSight Demo Bank",
            currency=user.preferred_currency,
            initial_balance=Decimal("15000.00"),
        ),
    )

    sample_txs = [
        ("income", "Salary", "Monthly Salary Deposit", Decimal("6500.00"), today - timedelta(days=25), "bank_transfer"),
        ("income", "Freelance", "Analytics Consulting Retainer", Decimal("1450.00"), today - timedelta(days=12), "bank_transfer"),
        ("income", "Interest", "Savings Interest Payout", Decimal("58.40"), today - timedelta(days=5), "bank_transfer"),
        ("expense", "Housing", "Monthly Apartment Rent", Decimal("1950.00"), today - timedelta(days=24), "bank_transfer"),
        ("expense", "Food", "Whole Foods Groceries", Decimal("342.80"), today - timedelta(days=18), "debit_card"),
        ("expense", "Utilities", "Electricity & Fiber Internet", Decimal("185.50"), today - timedelta(days=15), "bank_transfer"),
        ("expense", "Transportation", "Metro Pass & Fuel", Decimal("140.00"), today - timedelta(days=11), "credit_card"),
        ("expense", "Healthcare", "Dental & Pharmacy", Decimal("210.00"), today - timedelta(days=8), "credit_card"),
        ("expense", "Entertainment", "Streaming & Concert Tickets", Decimal("96.00"), today - timedelta(days=4), "credit_card"),
        ("expense", "Shopping", "Office Ergonomics", Decimal("275.00"), today - timedelta(days=2), "credit_card"),
    ]
    for tx_type, cat, title, amt, tx_date, method in sample_txs:
        finance_service.create_transaction(
            db,
            user,
            TransactionCreate(
                transaction_type=tx_type,  # type: ignore[arg-type]
                category_name=cat,
                title=f"[Demo] {title}",
                amount=amt,
                currency=user.preferred_currency,
                transaction_date=tx_date,
                payment_method=method,  # type: ignore[arg-type]
                account_id=checking.id,
            ),
        )

    investment_service.create_investment(
        db,
        user,
        InvestmentCreate(
            name="S&P 500 Index ETF (Demo)",
            symbol="SPY",
            asset_type="etfs",
            quantity=Decimal("25"),
            average_buy_price=Decimal("440.00"),
            current_unit_price=Decimal("485.00"),
            currency=user.preferred_currency,
            valuation_source="manual",
        ),
    )
    investment_service.create_investment(
        db,
        user,
        InvestmentCreate(
            name="Treasury Bond Fund (Demo)",
            symbol="BND",
            asset_type="bonds",
            quantity=Decimal("50"),
            average_buy_price=Decimal("72.00"),
            current_unit_price=Decimal("74.50"),
            currency=user.preferred_currency,
            valuation_source="manual",
        ),
    )

    planning_service.create_budget(
        db,
        user,
        BudgetCreate(
            name="Monthly Operating Budget (Demo)",
            period_type="monthly",
            start_date=month_start,
            end_date=month_end,
            total_limit=Decimal("4000.00"),
            alert_threshold_pct=80,
            currency=user.preferred_currency,
            categories=[
                BudgetCategoryInput(category_name="Housing", allocated_amount=Decimal("2000.00")),
                BudgetCategoryInput(category_name="Food", allocated_amount=Decimal("600.00")),
                BudgetCategoryInput(category_name="Utilities", allocated_amount=Decimal("300.00")),
            ],
        ),
    )

    planning_service.create_goal(
        db,
        user,
        FinancialGoalCreate(
            name="Emergency Fund (Demo)",
            goal_type="emergency_fund",
            target_amount=Decimal("25000.00"),
            current_amount=Decimal("15000.00"),
            currency=user.preferred_currency,
            target_date=today + timedelta(days=365),
            priority="high",
        ),
    )

    return {
        "accounts_created": 2,
        "transactions_created": len(sample_txs),
        "investments_created": 2,
        "budgets_created": 1,
        "goals_created": 1,
    }
